const { execFileSync } = require('node:child_process');
const path = require('node:path');

require('dotenv').config();

const root = path.resolve(__dirname, '..', '..');
const script = path.join(root, 'trilogy_language_server', 'build_language_server.py');
const windows = process.platform === 'win32';
const python = process.env.pythonLocation
    ? path.join(process.env.pythonLocation, windows ? 'python.exe' : 'python')
    : path.join(root, '.venv', windows ? 'Scripts/python.exe' : 'bin/python');

// Native builds (including cryptography on Intel Macs) need the runner's
// PATH and toolchain environment. Stream compiler output into the job log.
execFileSync(python, [script], { stdio: 'inherit' });
