// Browser-only demo adapter; no TRE access.
export const DEMO_KEY='mri-lesion-upenn-v1';
let casesPromise;
function cases(){
  if(!casesPromise)casesPromise=fetch(new URL(import.meta.env.BASE_URL+'demo/cases.json',document.baseURI))
    .then(r=>{if(!r.ok)throw Error('Demo case list unavailable');return r.json();});
  return casesPromise;
}
function all(){return JSON.parse(localStorage.getItem(DEMO_KEY)||'{}');}
function blank(){return {revision:0,completed:false,points:[]};}
export async function demoApi(path,options={}){
  if(path==='/api/session')return {reader:'Demo',csrf:''};
  const list=await cases();
  if(path==='/api/cases'){
    const saved=all();
    return list.map(c=>({...c,completed:!!saved[c.id]?.completed}));
  }
  const id=decodeURIComponent(path.split('/').pop());
  if(!list.some(c=>c.id===id))throw Error('Unknown demo case');
  const saved=all(), old=saved[id]||blank();
  if(options.method!=='PUT')return old;
  const input=JSON.parse(options.body);
  if(input.revision!==old.revision)throw Error('This case changed in another tab. Reload before editing.');
  const next={revision:old.revision+1,completed:input.completed,points:input.points};
  saved[id]=next;localStorage.setItem(DEMO_KEY,JSON.stringify(saved));return next;
}

function transform(a,p){return a.slice(0,3).map(row=>row[0]*p[0]+row[1]*p[1]+row[2]*p[2]+row[3]);}

// Display-only marker mask in the actual case's T1 voxel grid.
export function demoMarkers(points, geometry){
  const {shape,affine,inverse,spacing}=geometry;
  const [nx,ny,nz]=shape, buffer=new ArrayBuffer(352+nx*ny*nz);
  const h=new DataView(buffer), vox=new Uint8Array(buffer,352);
  const i16=(offset,value)=>h.setInt16(offset,value,true);
  const f32=(offset,value)=>h.setFloat32(offset,value,true);
  h.setInt32(0,348,true);
  [3,nx,ny,nz,1,1,1,1].forEach((v,i)=>i16(40+2*i,v));
  i16(70,2);i16(72,8);
  [1,...spacing,1,1,1,1].forEach((v,i)=>f32(76+4*i,v));
  f32(108,352);f32(112,1);h.setUint8(123,2);
  i16(254,1);
  affine.slice(0,3).flat().forEach((v,i)=>f32(280+4*i,v));
  new Uint8Array(buffer,344,4).set([110,43,49,0]);
  const reach=inverse.slice(0,3).map(row=>Math.ceil(2*Math.hypot(...row.slice(0,3)))+1);
  for(const p of points){
    const c=transform(inverse,p.mm), r=c.map(Math.round);
    for(let z=Math.max(0,r[2]-reach[2]);z<=Math.min(nz-1,r[2]+reach[2]);z++)
    for(let y=Math.max(0,r[1]-reach[1]);y<=Math.min(ny-1,r[1]+reach[1]);y++)
    for(let x=Math.max(0,r[0]-reach[0]);x<=Math.min(nx-1,r[0]+reach[0]);x++){
      const w=transform(affine,[x,y,z]);
      if((x===r[0]&&y===r[1]&&z===r[2])||Math.hypot(...w.map((v,i)=>v-p.mm[i]))<=2)vox[x+nx*(y+ny*z)]=1;
    }
  }
  return new File([buffer],'markers.nii',{type:'application/octet-stream'});
}
