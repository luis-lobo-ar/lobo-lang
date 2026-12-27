use crate::model::{Summary,Event};
pub fn run(events:&[Event],initial:i64)->Summary {Summary {balance:initial,rejected:0,peak:initial,audit:Vec::new()}}
