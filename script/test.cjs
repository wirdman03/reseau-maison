const fs=require('node:fs');const path=require('node:path');const {spawnSync}=require('node:child_process');
const root=path.resolve(__dirname,'..');const files=fs.readdirSync(path.join(root,'tests')).filter(name=>name.endsWith('.test.cjs')||name.endsWith('.mjs')).map(name=>path.join(root,'tests',name));
const result=spawnSync(process.execPath,['--test',...files],{cwd:root,stdio:'inherit'});process.exit(result.status??1);
