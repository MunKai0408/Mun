const fs=require('fs'), vm=require('vm'), path=require('path');
try{
  const code=fs.readFileSync(path.join(__dirname,'wt.obf.js'),'utf8');
  const sandbox={};
  sandbox.window=sandbox; sandbox.self=sandbox; sandbox.globalThis=sandbox;
  sandbox.document={documentElement:{}, createElement:()=>({style:{}}), cookie:''};
  sandbox.navigator={userAgent:process.argv[4]};
  sandbox.location={href:process.argv[5], hostname:'gofile.io'};
  sandbox.console=console; sandbox.setTimeout=setTimeout;
  vm.createContext(sandbox);
  vm.runInContext(code, sandbox, {timeout:30000});
  const token=fs.readFileSync(process.argv[3],'utf8').trim();
  process.stdout.write(String(sandbox.generateWT(token)));
}catch(e){
  console.error('genwt failed:', e && e.stack || e);
  process.exit(1);
}
