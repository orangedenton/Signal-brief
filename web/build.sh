#!/bin/sh
# Rebuild web/index.html from app.tsx + Brief.tsx (needs node_modules with react, react-dom, esbuild).
set -e
cd "$(dirname "$0")"
NM=${NM:-node_modules}
$NM/.bin/esbuild app.tsx --bundle --minify --format=iife --jsx=automatic --define:process.env.NODE_ENV='"production"' --outfile=bundle.js --log-level=warning
python3 -c "s=open('shell.html').read();b=open('bundle.js').read();open('index.html','w').write(s.replace('/*BUNDLE*/',b))"
rm bundle.js
