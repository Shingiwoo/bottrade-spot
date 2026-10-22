'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const code = fs.readFileSync(path.join(__dirname,'../../spot_v4_web/static/sonar.js'),'utf8');
async function check({fastState='AVAILABLE',fastRows=1,fastStale=false,sonarStatus=200,omitProjection=false}) {
  const nodes=new Map();
  const node=id=>{
    if(!nodes.has(id)){
      const el={id,textContent:'',innerHTML:'',value:({pageSize:'25',stateFilter:'all',scoreFilter:'30',pulseFilter:'all'})[id]||'',
        className:'',dataset:{},disabled:false,title:'',children:[],classList:{add(){}},
        addEventListener(){},querySelector(){return {addEventListener(){}}},appendChild(v){this.children.push(v)},replaceChildren(...v){this.children=v}};
      nodes.set(id,el);
    }
    return nodes.get(id);
  };
  const document={hidden:false,getElementById:node,addEventListener(){},
    createElement:tag=>node('tmp'+String(nodes.size)+tag),
    createDocumentFragment:()=>({children:[],appendChild(v){this.children.push(v)}})};
  const now=new Date();
  const rows=[{symbol:'EXAMPLEUSDT',attention_score:75,sonar_state:'WATCH',sonar_pulse_count:2,last_seen_at:now.toISOString()}];
  const sonar={ui:{status:'FRESH'},source_evaluated_at:new Date(Date.now()-3*60*60*1000).toISOString(),
    summary:{total:100,watch:27,building:12,decision_forward:{registered_episodes:200}},rows,
    pagination:{page:1,pages:1,total:100,from:1,to:1}};
  if(!omitProjection){
    sonar.fast_evidence={status:fastState,counts:{ready_for_review:fastRows,total:fastRows,stale:fastStale?1:0},
      items:Array.from({length:fastRows},()=>({evidence_id:'FAST_DEMO',label:'FAST demo',technical_health:fastStale?'STALE':'FRESH',maturity:'COLLECTING',review_ready:!fastStale,promotion_ready:false}))};
  }
  let fetchCount=0;
  const fetch=async url=>{
    fetchCount++;
    assert.ok(url.startsWith('/api/v2/sonar?'),'Browser must never call private Research API');
    return {ok:sonarStatus===200,status:sonarStatus,json:async()=>sonar};
  };
  const ctx=vm.createContext({document,window:{addEventListener(){}},fetch,URLSearchParams,Date,Number,Math,
    setTimeout:()=>1,clearTimeout:()=>{},console});
  vm.runInContext(code,ctx,{filename:'sonar.js'});
  for(let i=0;i<12;i++)await Promise.resolve();
  const message=node('sonarStatus').textContent;
  assert.equal(fetchCount,1,'Exactly one public request expected');
  if(sonarStatus===200){
    assert.equal(node('mTotal').textContent,100);
    assert.equal(node('mWatch').textContent,27);
    assert.equal(node('sonarRows').children.length,1);
    assert.match(message,/SNAPSHOT LAMA/,'Old Sonar must not be labeled live');
    if(fastState==='AVAILABLE' && !omitProjection){
      assert.match(message,new RegExp(fastRows+' review-ready'));
      if(fastRows)assert.match(node('fastEvidenceCards').innerHTML,/FAST demo/);
      if(fastStale)assert.match(node('fastEvidenceCards').innerHTML,/STALE/);
    } else {
      assert.match(message,/FAST evidence internal belum tersedia/);
      assert.match(node('fastEvidenceCards').innerHTML,/FAST evidence internal belum tersedia/);
    }
  } else {
    assert.match(message,/Sonar API tidak tersedia/);
    assert.equal(node('mTotal').textContent,'—');
  }
}
(async()=>{
  await check({});
  await check({fastRows:1,fastStale:true});
  await check({fastRows:0});
  await check({fastState:'UNAVAILABLE'});
  await check({omitProjection:true});
  await check({sonarStatus:503});
  console.log('SONAR_PUBLIC_PRIVATE_EVIDENCE_ISOLATION=6 PASS');
})().catch(e=>{console.error(e);process.exitCode=1});
