import {useEffect,useState} from 'react';
const BASE=import.meta.env.VITE_API_URL||'http://127.0.0.1:8000';
export async function api(path,{method='GET',body}={}){
  const headers={},token=sessionStorage.getItem('token');
  if(token)headers.Authorization='Bearer '+token;
  if(body&&!(body instanceof FormData)&&!(body instanceof URLSearchParams)){headers['Content-Type']='application/json';body=JSON.stringify(body)}
  const r=await fetch(BASE+path,{method,headers,body}).catch(()=>{throw Error('Serveur injoignable. Lancez le backend puis réessayez.')});
  const data=await r.json().catch(()=>({}));
  if(r.status===401&&token){sessionStorage.clear();location.reload()}
  if(!r.ok)throw Error(data.message||data.detail||'Erreur '+r.status);
  return data;
}
export function useData(path){
  const [s,set]=useState({loading:true}),[n,setN]=useState(0);
  useEffect(()=>{let on=true;set(o=>({...o,loading:o.data===undefined,error:null}));
    api(path).then(data=>on&&set({data})).catch(e=>on&&set(o=>({...o,loading:false,error:e.message})));return()=>{on=false}},[path,n]);
  return {...s,reload:()=>setN(n+1)};
}
