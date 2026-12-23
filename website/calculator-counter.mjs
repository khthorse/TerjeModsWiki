let nextId=0;

// Empty optional fields mean unknown. Invalid edits remain visible for correction.
export function integerCounter(el, {label, min=0, max, value=null, optional=false, onChange}) {
  const node=el("div",undefined,"integer-counter");
  const title=el("label",label);
  const input=el("input");
  input.inputMode="numeric";
  input.placeholder=optional?"Unknown":"";
  input.setAttribute("aria-label",label);
  const error=el("small");
  error.setAttribute("role","alert");
  const row=el("div",undefined,"counter-row");
  function button(delta) {
    const control=el("button",delta<0?"−":"+");
    control.type="button";
    control.setAttribute("aria-label",(delta<0?"Decrease ":"Increase ")+label);
    control.addEventListener("click",()=>step(delta));
    return control;
  }
  const minus=button(-1), plus=button(1);
  let current;
  function read() {
    const candidate=/^[0-9]+$/.test(input.value)?Number(input.value):NaN;
    current=optional && input.value===""?null:
      Number.isSafeInteger(candidate) && candidate>=min && candidate<=max?candidate:NaN;
    const invalid=Number.isNaN(current);
    input.setAttribute("aria-invalid",String(invalid));
    error.textContent=invalid?"Enter a whole number from "+min+" to "+max+".":"";
    minus.disabled=invalid || current===null || current<=min;
    plus.disabled=invalid || current!==null && current>=max;
  }
  function set(next, limit=max) {
    max=limit;
    input.value=String(next??"");
    read();
  }
  function step(delta) {
    if ((delta<0?minus:plus).disabled) return;
    set(current===null?min:current+delta);
    onChange();
  }
  input.addEventListener("input",()=>{read();onChange()});
  input.addEventListener("keydown",event=>{
    if (event.key==="ArrowUp" || event.key==="ArrowDown") {
      event.preventDefault();
      step(event.key==="ArrowUp"?1:-1);
    }
  });
  input.id="calculator-counter-"+(++nextId);
  title.htmlFor=input.id;
  error.id=input.id+"-error";
  input.setAttribute("aria-describedby",error.id);
  row.append(minus,input,plus);
  node.append(title,row,error);
  set(value);
  return {node,title,set,get value(){return current}};
}
