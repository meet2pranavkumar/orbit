import logos from './logos.json'
import {useEffect,useRef,useState,type ReactNode} from 'react'
import {Bookmark,Check,X} from 'lucide-react'
import {type Row} from './model'

const marks: Record<string,string> = logos
export function Logo({name}:{name:string}){
  const [bad,fail]=useState('')
  const logo=marks[name.replaceAll(' ','')]
  return bad===name||typeof logo!=='string'?<span className="fallback" aria-hidden="true">{name[0]}</span>:
   <img className="logo" src={logo} alt="" onError={()=>fail(name)}/>
}
export function External({item,children}:{item:Row,children:ReactNode}){
  return <a href={item.u} target="_blank" rel="noopener noreferrer">{children}</a>
}
export type Marks={saved:Row[],mark:(r:Row)=>void}
export function Save({item,marks}:{item:Row,marks:Marks}){
  const on=marks.saved.some(i=>i.u===item.u)
  return <button className="save" aria-pressed={on} aria-label={(on?'Unsave ':'Save ')+item.t} onClick={()=>marks.mark(item)}>
    <Bookmark size={20} fill={on?'currentColor':'none'}/>
  </button>
}
export function Modal({title,close,children}:{title:string,close:()=>void,children:ReactNode}){
  const ref=useRef<HTMLDialogElement>(null)
  useEffect(()=>{
    const el=ref.current!
    el.showModal()
    return ()=>el.close()
  },[])
  return <dialog aria-labelledby="modal-heading" ref={ref} onCancel={close} onClick={e=>{if(e.target===ref.current)close()}}>
    <div className="dialog-body"><div className="dialog-head"><h2 id="modal-heading">{title}</h2>
    <button aria-label="Close" className="close" onClick={close}><X size={21}/></button></div>{children}</div>
  </dialog>
}
export function Choice({name,on,click}:{name:string,on:boolean,click:()=>void}){
  return <button aria-pressed={on} className="choice" onClick={click}>{on&&<Check size={14}/>}{name}</button>
}
