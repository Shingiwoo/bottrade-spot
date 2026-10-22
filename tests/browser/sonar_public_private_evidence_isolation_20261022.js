'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const code = fs.readFileSync(path.join(__dirname,'../../spot_v4_web/static/sonar.js'),'utf8');

async function check({evidenceStatus=401,networkFailure=false,sonarStatus=200,sonarRows=1}) {
  const nodes = new Map();
  const node = id => {
    if (!nodes.has(id)) {
      const el = {id,textContent:'',innerHTML:'',value:({pageSize:'25',stateFilter:'all',scoreFilter:'30',pulseFilter:'all'})[id]||'',
        className:'',dataset:{},disabled:false,title:'',children:[],classList:{add(){}},
        addEventListener(){},querySelector(){return {addEventListener(){}}},
        appendChild(v){this.children.push(v)},replaceChildren(...v){this.children=v}};
      nodes.set(id,el);
    }
    return nodes.get(id);
  };
  const document={hidden:false,getElementById:node,addEventListener(){},
    createElement:tag=>node('tmp'+String(nodes.size)+tag),
    createDocumentFragment:()=>({children:[],appendChild(v){this.children.push(v)}})};
  const rows=Array.from({length:sonarRows},(_,i)=>({symbol:'COIN'+i+'USDT',attention_score:75,sonar_state:'WATCH',sonar_pulse_count:2,last_seen_at:new Date().toISOString()}));
  const sonar={ui:{status:'FRESH'},source_evaluated_at:new Date(Date.now()-3*60*60*1000).toISOString(),
    summary:{total:100,watch:27,building:12,decision_forward:{registered_episodes:200}},rows,
    pagination:{page:1,pages:1,total:100,from:1,to:sonarRows}};
  const fetch=async url=>{
    if(url.startsWith('/api/v2/sonar?'))return {ok:sonarStatus===200,status:sonarStatus,json:async()=>sonar};
    if(url==='/api/v2/research/evidence'){
      if(networkFailure)throw new Error('evidence transport disconnected');
      return {ok:evidenceStatus===200,status:evidenceStatus,json:async()=>({items:[{evidence_id:'FAST_DEMO',label:'FAST demo'}],counts:{ready_for_review:7}})};
    }
    throw Error('Unexpected URL '+url);
  };
  const ctx=vm.createContext({document,window:{addEventListener(){}},fetch,URLSearchParams,Date,Number,Math,
    setTimeout:()=>1,clearTimeout:()=>{},console});
  vm.runInContext(code,ctx,{filename:'sonar.js'});
  for(let i=0;i<12;i++)await Promise.resolve();
  const text=node('sonarStatus').textContent;
  if(sonarStatus===200){
    assert.equal(node('mTotal').textContent,100,'Public Sonar summary must remain present');
    assert.equal(node('mWatch').textContent,27);
    assert.equal(node('sonarRows').children.length,1);
    assert.match(text,/SNAPSHOT LAMA/,'Outdated producer cannot be labeled as live');
    assert.doesNotMatch(text,/read model tidak tersedia/);
    if(evidenceStatus===401){
      assert.match(text,/memerlukan login private/);
      assert.match(node('fastEvidenceCards').innerHTML,/memerlukan login private/);
    }else if(networkFailure){
      assert.match(text,/FAST evidence API tidak tersedia/);
    }else if(evidenceStatus===200){
      assert.match(text,/7 review-ready/);
      assert.match(node('fastEvidenceCards').innerHTML,/FAST demo/);
    }
  }else{
    assert.match(text,/Sonar API tidak tersedia/);
    assert.equal(node('mTotal').textContent,'—');
  }
}
(async()=>{
  await check({evidenceStatus:401});
  await check({evidenceStatus:403});
  await check({evidenceStatus:503});
  await check({evidenceStatus:200,networkFailure:true});
  await check({evidenceStatus:200});
  await check({sonarStatus:503,evidenceStatus:401});
  console.log('SONAR_PUBLIC_PRIVATE_EVIDENCE_ISOLATION=6 PASS');
})().catch(e=>{console.error(e);process.exitCode=1});
