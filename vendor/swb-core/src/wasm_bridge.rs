//! C ABI exports for running `swb-core` + `MatchCore` inside Cloudflare Workers / WebAssembly.

use std::cell::RefCell;

use serde::Deserialize;

use crate::bundle::load_bundle_str;
use crate::web_bridge::MatchCore;

static EMBEDDED_BUNDLE: &str = include_str!("../data/bundle.json");

thread_local! {
    static LAST_OUT: RefCell<Vec<u8>> = const { RefCell::new(Vec::new()) };
}

fn set_out(s: &str) {
    LAST_OUT.with(|buf| {
        let mut b = buf.borrow_mut();
        b.clear();
        b.extend_from_slice(s.as_bytes());
    });
}

fn read_str(ptr: *const u8, len: usize) -> Result<String, String> {
    if ptr.is_null() && len > 0 {
        return Err("null input pointer".to_string());
    }
    let slice = if len == 0 {
        &[][..]
    } else {
        unsafe { std::slice::from_raw_parts(ptr, len) }
    };
    std::str::from_utf8(slice)
        .map(|s| s.to_string())
        .map_err(|e| format!("invalid utf-8: {e}"))
}

#[derive(Deserialize)]
struct MatchInitPayload {
    deck0: Vec<i64>,
    class0: i64,
    deck1: Vec<i64>,
    class1: i64,
    seed: u64,
    #[serde(default)]
    starting_player: Option<i64>,
    #[serde(default)]
    commands: Vec<serde_json::Value>,
}

#[no_mangle]
pub extern "C" fn swb_alloc(len: usize) -> *mut u8 {
    if len == 0 {
        return std::ptr::null_mut();
    }
    let mut buf = Vec::<u8>::with_capacity(len);
    let ptr = buf.as_mut_ptr();
    std::mem::forget(buf);
    ptr
}

#[no_mangle]
pub extern "C" fn swb_free(ptr: *mut u8, len: usize) {
    if !ptr.is_null() && len > 0 {
        unsafe {
            drop(Vec::from_raw_parts(ptr, 0, len));
        }
    }
}

#[no_mangle]
pub extern "C" fn swb_out_ptr() -> *const u8 {
    LAST_OUT.with(|buf| buf.borrow().as_ptr())
}

#[no_mangle]
pub extern "C" fn swb_out_len() -> usize {
    LAST_OUT.with(|buf| buf.borrow().len())
}

#[no_mangle]
pub extern "C" fn swb_init_embedded() -> i32 {
    match load_bundle_str(EMBEDDED_BUNDLE) {
        Ok(b) => {
            set_out(&format!("{}:{}:{}", b.cards.len(), b.rules.len(), b.rules_sha256));
            0
        }
        Err(e) => {
            set_out(&e);
            -1
        }
    }
}

#[no_mangle]
pub extern "C" fn swb_match_new(ptr: *const u8, len: usize) -> *mut MatchCore {
    let raw = match read_str(ptr, len) {
        Ok(s) => s,
        Err(e) => {
            set_out(&e);
            return std::ptr::null_mut();
        }
    };
    let req: MatchInitPayload = match serde_json::from_str(&raw) {
        Ok(r) => r,
        Err(e) => {
            set_out(&format!("invalid init json: {e}"));
            return std::ptr::null_mut();
        }
    };
    match MatchCore::new(
        req.deck0,
        req.class0,
        req.deck1,
        req.class1,
        req.seed,
        req.starting_player,
    ) {
        Ok(mut mc) => {
            for cmd_val in &req.commands {
                let cmd_s = cmd_val.to_string();
                if let Err(e) = mc.apply_command_json(&cmd_s) {
                    set_out(&format!("replay command failed: {e}"));
                    return std::ptr::null_mut();
                }
            }
            Box::into_raw(Box::new(mc))
        }
        Err(e) => {
            set_out(&e);
            std::ptr::null_mut()
        }
    }
}

#[no_mangle]
pub extern "C" fn swb_match_clone(ptr: *const MatchCore) -> *mut MatchCore {
    if ptr.is_null() {
        return std::ptr::null_mut();
    }
    let m = unsafe { &*ptr };
    Box::into_raw(Box::new(m.clone()))
}

#[no_mangle]
pub extern "C" fn swb_match_free(ptr: *mut MatchCore) {
    if !ptr.is_null() {
        unsafe {
            drop(Box::from_raw(ptr));
        }
    }
}

#[no_mangle]
pub extern "C" fn swb_apply_command(ptr: *mut MatchCore, cmd_ptr: *const u8, cmd_len: usize) -> i32 {
    if ptr.is_null() {
        set_out("null match pointer");
        return -1;
    }
    let cmd = match read_str(cmd_ptr, cmd_len) {
        Ok(s) => s,
        Err(e) => {
            set_out(&e);
            return -1;
        }
    };
    let m = unsafe { &mut *ptr };
    match m.apply_command_json(&cmd) {
        Ok(()) => 0,
        Err(e) => {
            set_out(&e);
            -1
        }
    }
}

#[no_mangle]
pub extern "C" fn swb_legal_commands(ptr: *mut MatchCore) -> i32 {
    if ptr.is_null() {
        set_out("null match pointer");
        return -1;
    }
    let m = unsafe { &mut *ptr };
    match m.legal_commands_json() {
        Ok(json_s) => {
            set_out(&json_s);
            0
        }
        Err(e) => {
            set_out(&e);
            -1
        }
    }
}

#[no_mangle]
pub extern "C" fn swb_export_state(ptr: *const MatchCore) -> i32 {
    if ptr.is_null() {
        set_out("null match pointer");
        return -1;
    }
    let m = unsafe { &*ptr };
    match m.export_state_json() {
        Ok(json_s) => {
            set_out(&json_s);
            0
        }
        Err(e) => {
            set_out(&e);
            -1
        }
    }
}

#[no_mangle]
pub extern "C" fn swb_ai_choose(ptr: *mut MatchCore, worlds: usize, beam: usize, reply: i32) -> i32 {
    if ptr.is_null() {
        set_out("null match pointer");
        return -1;
    }
    let m = unsafe { &mut *ptr };
    match m.ai_choose_command_json(worlds, beam, reply != 0, None) {
        Ok(json_s) => {
            set_out(&json_s);
            0
        }
        Err(e) => {
            set_out(&e);
            -1
        }
    }
}
