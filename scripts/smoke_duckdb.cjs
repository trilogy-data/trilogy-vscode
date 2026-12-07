// Load DuckDB as the extracted extension does, away from the build's node_modules.
const assert = require('node:assert/strict');
const { createRequire } = require('node:module');
const path = require('node:path');

assert.equal(process.platform + '-' + process.arch, process.argv[2]);
const fromExtension = createRequire(path.resolve('extension.js'));
const { DuckDBInstance } = fromExtension('@duckdb/node-api');

async function main() {
    const db = await DuckDBInstance.create(':memory:');
    const connection = await db.connect();
    try {
        const result = await connection.runAndReadAll('SELECT 6 * 7');
        assert.deepEqual(result.getRows(), [[42]]);
        console.log('Packaged DuckDB returned 42');
    } finally {
        connection.closeSync();
        db.closeSync();
    }
}

main().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
