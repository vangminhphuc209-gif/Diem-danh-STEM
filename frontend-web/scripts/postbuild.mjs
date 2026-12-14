import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, '..');
const distDir = path.join(rootDir, 'dist');
const distAssetsDir = path.join(distDir, 'assets');
const assetsDir = path.join(rootDir, 'assets');

const HASHED_ASSET_RE = /^.+-[A-Za-z0-9_-]{6,}\.(?:js|mjs|css|map|webmanifest|png|jpg|jpeg|webp|svg|woff2?)$/i;

function ensureDir(dirPath) {
  fs.mkdirSync(dirPath, { recursive: true });
}

function pruneStaleHashedAssets(targetDir) {
  if (!fs.existsSync(targetDir)) return 0;
  let removed = 0;
  for (const entry of fs.readdirSync(targetDir, { withFileTypes: true })) {
    if (!entry.isFile()) continue;
    if (entry.name === 'qr_install_android.png') continue;
    if (HASHED_ASSET_RE.test(entry.name)) {
      fs.rmSync(path.join(targetDir, entry.name), { force: true });
      removed++;
    }
  }
  return removed;
}

function copyIfExists(src, dest, { cleanDestDir = false } = {}) {
  if (!fs.existsSync(src)) return false;
  const stat = fs.statSync(src);
  if (stat.isDirectory()) {
    if (cleanDestDir && fs.existsSync(dest)) {
      fs.rmSync(dest, { recursive: true, force: true });
    }
    ensureDir(path.dirname(dest));
    fs.cpSync(src, dest, { recursive: true, force: true });
  } else {
    ensureDir(path.dirname(dest));
    fs.cpSync(src, dest, { force: true });
  }
  return true;
}

if (!fs.existsSync(distDir)) {
  throw new Error(`[postbuild] Missing Vite build output directory: ${distDir}`);
}

ensureDir(assetsDir);
ensureDir(distAssetsDir);

// 1. Remove accumulated stale Vite bundles from frontend-web/assets/
const prunedCount = pruneStaleHashedAssets(assetsDir);

// 2. Sync freshly built Vite bundles & chunks from dist/assets/ -> frontend-web/assets/
let syncedCount = 0;
for (const entry of fs.readdirSync(distAssetsDir, { withFileTypes: true })) {
  const srcPath = path.join(distAssetsDir, entry.name);
  const destPath = path.join(assetsDir, entry.name);
  copyIfExists(srcPath, destPath);
  syncedCount++;
}

// 3. Copy root static/PWA/config files into dist/ so dist/ is self-contained
const rootFiles = ['config.js', 'sw.js', 'manifest.json', 'manifest.webmanifest'];
const copiedRootFiles = [];
for (const file of rootFiles) {
  if (copyIfExists(path.join(rootDir, file), path.join(distDir, file))) {
    copiedRootFiles.push(file);
  }
}

// 4. Copy /app/ SPA into dist/app/
const copiedApp = copyIfExists(path.join(rootDir, 'app'), path.join(distDir, 'app'), { cleanDestDir: true });

// 5. Copy shared static asset folders (js, css, icons) & static images into dist/assets/
const assetSubDirs = ['js', 'css', 'icons'];
const copiedAssetDirs = [];
for (const sub of assetSubDirs) {
  if (copyIfExists(path.join(assetsDir, sub), path.join(distAssetsDir, sub), { cleanDestDir: true })) {
    copiedAssetDirs.push(`assets/${sub}`);
  }
}
copyIfExists(path.join(assetsDir, 'qr_install_android.png'), path.join(distAssetsDir, 'qr_install_android.png'));

console.log(
  `[postbuild] Pruned ${prunedCount} stale asset(s), synced ${syncedCount} Vite asset(s) -> assets/, ` +
  `copied [${copiedRootFiles.join(', ')}]${copiedApp ? ', app/' : ''}, [${copiedAssetDirs.join(', ')}] -> dist/`
);
