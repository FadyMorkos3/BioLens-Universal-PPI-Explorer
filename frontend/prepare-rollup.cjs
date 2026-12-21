const fs = require('node:fs')
const path = require('node:path')

if (process.platform !== 'win32') process.exit(0)

try {
  require('@rollup/rollup-win32-x64-msvc')
  process.exit(0)
} catch (error) {
  if (error.code !== 'ERR_DLOPEN_FAILED') throw error
}

const viteEntry = require.resolve('vite')
const nativePath = path.resolve(path.dirname(viteEntry), '..', '..', 'node_modules', 'rollup', 'dist', 'native.js')
const wasmEntry = require.resolve('@rollup/wasm-node')
const wasmNative = path.join(path.dirname(wasmEntry), 'native.js')
let relative = path.relative(path.dirname(nativePath), wasmNative).replaceAll('\\', '/')
if (!relative.startsWith('.')) relative = `./${relative}`
fs.writeFileSync(nativePath, `module.exports = require(${JSON.stringify(relative)})\n`)
console.log('Rollup is using its official WebAssembly fallback for this Windows runtime.')
