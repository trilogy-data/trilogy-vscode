# Trilogy LSP + VsCode Extension

## trilogy_language_server

Python based language server for the Trilogy language.

## editors/vscode

VSCode extension that bundles it.

## Development

### Running the VSCode Extension in Dev Mode

1. Install dependencies:
   ```bash
   cd editors/vscode
   pnpm install
   ```

2. Open the extension folder in VSCode:
   ```bash
   code editors/vscode
   ```

3. Press **F5** (or go to Run → Start Debugging)

This launches a new VSCode window (Extension Development Host) with the extension loaded. You can set breakpoints and debug from the original window.

### Verifying a platform-specific VSIX

Build on a machine that matches the VS Code target. `vsce --target` sets the
package label while PyInstaller and pnpm select native binaries for the host.
For example, on Linux ARM64, run these commands from the repository root
with the Python build environment in `.venv`.

```sh
cd editors/vscode
pnpm install --shamefully-hoist --frozen-lockfile
pnpm exec vsce package --no-dependencies --target linux-arm64 --out linux-arm64.vsix
python ../../scripts/verify_vsix.py linux-arm64 linux-arm64.vsix
```

The verifier checks the manifest and native binaries, starts the extracted
language server in test mode, and runs a query with the packaged DuckDB binding.
Only run it on trusted packages. To test all five targets without publishing,
run **Build and Publish VS Code Extension** manually in GitHub Actions.
Publishing requires a push to `main` or a `v*` tag and successful checks on every target.
