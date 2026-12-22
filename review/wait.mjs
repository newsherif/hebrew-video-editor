#!/usr/bin/env node
// Blocks until the reviewer clicks "send comments" or "approve", then prints the review and exits.
// Usage: node wait.mjs <project-dir>
import fs from 'node:fs';
import path from 'node:path';

const file = path.join(path.resolve(process.argv[2] || '.'), 'review', 'review.json');
const read = () => { try { return JSON.parse(fs.readFileSync(file, 'utf8')); } catch { return {}; } };

const check = () => {
  const r = read();
  if (r.status === 'submitted' || r.status === 'approved') {
    const open = Object.entries(r.comments || {}).filter(([, c]) => c.state !== 'done');
    console.log(`STATUS ${r.status} round=${r.round} open=${open.length}`);
    console.log(JSON.stringify(r, null, 2));
    process.exit(0);
  }
};
check();
setInterval(check, 2000);
