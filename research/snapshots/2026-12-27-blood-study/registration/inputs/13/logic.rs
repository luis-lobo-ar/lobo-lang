use crate::model::{Summary,Job};
pub fn run(jobs:&[Job],budget:i64)->Summary {Summary {order:Vec::new(),spent:0,blocked:jobs.len() as i64}}
