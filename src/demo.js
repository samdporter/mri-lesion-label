// Browser-only adapter. No TRE URLs, credentials or clinical data.
const KEY='mri-lesion-demo-v1';
const cases=[
  {id:'DEMO001',sequences:['T1','T2','FLAIR']},
  {id:'DEMO002',sequences:['T1','FLAIR']},
  {id:'DEMO003',sequences:['T1']}
];
function all(){return JSON.parse(localStorage.getItem(KEY)||'{}');}
function blank(){return {revision:0,completed:false,points:[]};}
export async function demoApi(path,options={}){
  if(path==='/api/session')return {reader:'Demo',csrf:''};
  if(path==='/api/cases'){
    const saved=all();
    return cases.map(c=>({...c,completed:!!saved[c.id]?.completed}));
  }
  const id=decodeURIComponent(path.split('/').pop());
  if(!cases.some(c=>c.id===id))throw Error('Unknown demo case');
  const saved=all(), old=saved[id]||blank();
  if(options.method!=='PUT')return old;
  const input=JSON.parse(options.body);
  if(input.revision!==old.revision)throw Error('This case changed in another tab. Reload before editing.');
  const next={revision:old.revision+1,completed:input.completed,points:input.points};
  saved[id]=next;localStorage.setItem(KEY,JSON.stringify(saved));return next;
}

// NIfTI-1 uint8 marker image, matching demo_data.py exactly: 80×96×72,
// 2 mm isotropic RAS+ grid, translation (-80,-96,-72).
export function demoMarkers(points){
  const nx=80,ny=96,nz=72, buffer=new ArrayBuffer(352+nx*ny*nz);
  const h=new DataView(buffer), vox=new Uint8Array(buffer,352);
  const i16=(offset,value)=>h.setInt16(offset,value,true);
  const f32=(offset,value)=>h.setFloat32(offset,value,true);
  h.setInt32(0,348,true);
  [3,nx,ny,nz,1,1,1,1].forEach((v,i)=>i16(40+2*i,v));
  i16(70,2);i16(72,8);
  [1,2,2,2,1,1,1,1].forEach((v,i)=>f32(76+4*i,v));
  f32(108,352);f32(112,1);h.setUint8(123,2);
  i16(254,1);
  [2,0,0,-80,0,2,0,-96,0,0,2,-72].forEach((v,i)=>f32(280+4*i,v));
  new Uint8Array(buffer,344,4).set([110,43,49,0]);
  for(const p of points){
    const c=p.mm.map((v,i)=>(v+[80,96,72][i])/2);
    const r=c.map(Math.round);
    for(let z=r[2]-1;z<=r[2]+1;z++)for(let y=r[1]-1;y<=r[1]+1;y++)for(let x=r[0]-1;x<=r[0]+1;x++){
      if(x<0||x>=nx||y<0||y>=ny||z<0||z>=nz)continue;
      if((x===r[0]&&y===r[1]&&z===r[2])||Math.hypot(x-c[0],y-c[1],z-c[2])<=1)vox[x+nx*(y+ny*z)]=1;
    }
  }
  return new File([buffer],'markers.nii',{type:'application/octet-stream'});
}
