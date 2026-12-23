"""Serve a local review gallery for existing batch renders; never publish assets."""
import argparse
import hashlib
import json
import math
import os
import sys
import subprocess
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, unquote
import webbrowser
from functools import lru_cache

@lru_cache(maxsize=2048)
def _asset_digest(path, size, mtime_ns):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wiki_asset_entries(wiki):
    """Read verified catalog pairs, grouping identical files without changing reviews."""
    wiki = Path(wiki).resolve()
    assets = (wiki / "assets").resolve()
    catalog = json.loads((wiki / "data/item-catalog.raw.json").read_text(encoding="utf-8"))
    entries = {}
    def verified_file(record):
        if not isinstance(record, dict) or record.get("status") != "verified":
            return None
        rel = record.get("path")
        if not isinstance(rel, str) or not rel:
            return None
        path = (wiki / rel).resolve()
        if not path.is_relative_to(assets) or not path.is_file():
            return None
        try:
            stat = path.stat()
            return path, _asset_digest(path, stat.st_size, stat.st_mtime_ns)
        except OSError:
            return None
    for entry in catalog.get("entries", []):
        presentation = entry.get("presentation") or {}
        # Explicit variants come first so the primary shortcut does not replace
        # a real variant's label or appearance identifier.
        for appearance in [*presentation.get("appearances", []), presentation]:
            png = verified_file(appearance.get("thumbnail"))
            glb = verified_file(appearance.get("model"))
            if not png or not glb:
                continue
            pair = (png[1], glb[1])
            if pair not in entries:
                ident = str(appearance.get("id") or presentation.get("primary_appearance") or entry["id"])
                entries[pair] = dict(appearance_id=ident,
                    name=appearance.get("label") or entry.get("name") or entry["id"],
                    category=entry.get("category", ""), aliases=[],
                    png=png[0], glb=glb[0],
                    orbit=appearance["model"].get("camera_orbit") or "45deg 65deg 100%")
            if entry["id"] not in entries[pair]["aliases"]:
                entries[pair]["aliases"].append(entry["id"])
    return entries


def wiki_asset_pairs(wiki):
    """Exact PNG/GLB pairs referenced by the local wiki, not live deployment status."""
    return set(wiki_asset_entries(wiki))


def ensure_default_manifest(root, revision):
    """Start an empty local gallery without changing an existing manifest."""
    root.mkdir(parents=True, exist_ok=True)
    try:
        with (root / "manifest.json").open("x", encoding="utf-8") as output:
            json.dump({"revision": revision, "results": []}, output)
    except FileExistsError:
        pass


PAGE = """<!doctype html><meta charset=utf-8><title>TerjeMods thumbnail review</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#151819;color:#eee;font:15px system-ui}header{position:sticky;top:0;background:#202526;padding:14px 24px;z-index:1}button,input,select{font:inherit;padding:8px;background:#303738;color:#eee;border:1px solid #596364;border-radius:5px}button{cursor:pointer}main{padding:20px;display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}.card{background:#222829;border:2px solid #394444;border-radius:8px;padding:10px;min-width:0}.card[data-state=reference]{border-color:#77828b}.card[data-state=approved]{border-color:#58a878}.card[data-state=reject]{border-color:#cf6969}.card[data-state=rerender]{border-color:#d7ae57}.card img{width:100%;aspect-ratio:1;object-fit:contain;background:repeating-conic-gradient(#323839 0% 25%,#252a2b 0% 50%) 50%/24px 24px;cursor:zoom-in}.card h3{font-size:15px;margin:6px 0;overflow-wrap:anywhere}.muted{color:#abb8b8;font-size:12px;overflow-wrap:anywhere}.buttons{display:flex;gap:4px;flex-wrap:wrap}.buttons button{padding:5px;font-size:12px}dialog{background:#202526;color:white;border:1px solid #596364;max-width:95vw;max-height:95vh}dialog img{display:block;max-width:85vw;max-height:75vh;object-fit:contain}#error{color:#ff9e9e}button:disabled{opacity:.4} .selected{outline:2px solid white}
.report{width:min(820px,85vw);margin:12px 0;line-height:1.5}.report-badges{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}.report-badge{padding:4px 9px;border:1px solid #596364;border-radius:5px;background:#303738}.report-badge.good{color:#a0e5b4;border-color:#58a878}.report-badge.caution{color:#ffcf83;border-color:#d7ae57}.report-badge.bad{color:#ffaaaa;border-color:#cf6969}.report dl{display:grid;grid-template-columns:minmax(100px,155px) minmax(0,1fr);gap:4px 12px;margin:10px 0}.report dt{color:#abb8b8}.report dd{margin:0;overflow-wrap:anywhere}.report details{border-top:1px solid #485052;padding:10px 0}.report summary{cursor:pointer;font-weight:600}.report-scroll{overflow-x:auto}.report table{width:100%;border-collapse:collapse;font-size:13px}.report th,.report td{text-align:left;padding:7px 8px;border-bottom:1px solid #394444;vertical-align:top}.report td:first-child{overflow-wrap:anywhere;min-width:120px}.report pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:420px;overflow:auto;background:#151819;padding:12px;border-radius:5px;font-size:12px}.report ul{padding-left:22px;overflow-wrap:anywhere}.report .texture-path{font-size:11px;color:#abb8b8;overflow-wrap:anywhere}.report .texture-size{white-space:nowrap}#itemdialog{width:min(900px,95vw)}#large{margin:auto;max-width:100%;max-height:48vh}.report-message{margin:6px 0;color:#abb8b8}@media(max-width:550px){.report dl{grid-template-columns:1fr;gap:2px}.report dd{margin-bottom:7px}}
.review-pair{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px}.review-pair h4{margin:8px 0}.review-pair #large,.review-viewer{display:block;width:100%;height:clamp(200px,40vh,460px);max-height:none;object-fit:contain;background:#353a3b;border-radius:6px}.report{width:100%}#itemdialog{width:min(1100px,95vw)}#actions,#modelactions{margin-top:8px}.card[data-state=partial]{border-color:#77a8d2}@media(max-width:650px){.review-pair{grid-template-columns:1fr}}
</style>
<header><h2 style="margin:0 0 10px">Thumbnail review</h2><span id="counts"></span> <input id="query" title="Search rendered gallery entries by item name, class ID, category or alias. Changes the visible selection for bulk actions." placeholder="Search items..."> <select id="filter" title="Filter the gallery by PNG or 3D review status or rendering warnings. Bulk actions use the visible results."><option value="all">All</option><option value="pending">Unreviewed</option><option value="reference">Reference only</option><option value="alpha">Alpha candidates</option><option value="alpha-queued">Alpha queued</option><option value="warning">Render warnings</option><option value="model-pending">3D unreviewed</option><option value="model-rerender">3D rerender</option><option value="model-approved">3D approved</option><option value="model-reject">3D rejected</option><option value="approved">Approved</option><option value="reject">Rejected</option><option value="rerender">Rerender</option></select> <select id="wikifilter" aria-label="Wiki asset visibility" title="Compare the current PNG and GLB with verified assets referenced by this local wiki checkout. This is separate from review approval and live deployment."><option value="all">All wiki states</option><option value="hide">Hide already on wiki</option><option value="only">Only already on wiki</option></select> <button id="bulk" title="Approve PNG thumbnails only for currently visible, unreviewed items with a clean render status. Does not approve 3D models.">Approve visible clean PNGs</button><button id="bulk3d" title="Approve 3D for visible clean appearances whose PNG is already approved; confirm that you have inspected the models.">Approve 3D for approved PNGs</button><button id="queuevisible" title="Mark every currently visible item with a thumbnail for rerendering, using the active search and filter. Replaces their PNG approvals. Does not start rendering.">Queue visible for rerender</button> <button id="stageapproved" title="Copy eligible PNG and GLB pairs with matching independent approvals into the local wiki and update its catalog. Skips private or restricted assets. Does not commit, push or publish.">Release approved to local wiki</button> <button id="rendernew" title="Preview missing catalog appearances and choose exactly which to render. No rendering starts during discovery.">Discover missing models</button> <button id="renderqueue" title="Render only explicitly queued appearances, regardless of the current gallery filter. Does not render unrelated missing models.">Render queued items</button> <select id="device" title="Choose NVIDIA GPU or CPU for the next render batch. Does not rebuild the Docker image."><option value="gpu">GPU (NVIDIA)</option><option value="cpu">CPU</option></select> <label><input type="checkbox" id="groupgallery"> Group appearances</label> <button id="sourcesettings" title="Configure local source directories and refresh the vanilla class index.">Source settings</button> <span id="vanillastatus" class="muted"></span> <button id="showlog" title="Open the live renderer output in a popup. Closing the popup does not stop rendering.">Render log</button><div style="display:flex;align-items:center;gap:10px;margin-top:8px"><progress id="renderprogress" max="1" value="0" style="width:min(380px,45vw);height:18px"></progress><span id="renderstatus" role="status">Ready</span></div><p class="muted">Queue = mark for later rendering. Render = run the batch. Release = copy eligible approvals into the local wiki. Hover a control for details.</p><p class="muted">Click a thumbnail to enlarge. In preview: A approve, R reject, F rerender, arrow keys navigate. Thumbnail and 3D approvals are independent; nothing is published.</p><div id="error"></div></header><main></main><dialog id="sourcedialog" style="width:min(680px,92vw)"><h2>Source settings</h2><p>Choose the extracted DayZ project root containing the DZ folder, for example P:\\</p><label for="sourcepath">Official DayZ source directory</label><input id="sourcepath" style="display:block;width:95%;margin:8px 0" placeholder="P:\\"><button id="sourcebrowse">Browse…</button> <button id="sourcesave">Save path</button> <button id="sourceindex">Save &amp; rebuild index</button> <button id="sourceclose">Close</button><p id="sourceinfo" role="status"></p><p class="muted">Settings are saved locally. The game source is mounted read-only. Indexing does not render models.</p></dialog><dialog id="plandialog" style="width:min(900px,92vw);max-height:85vh"><h2>Missing model selection</h2><p id="planstatus"></p><input id="planquery" placeholder="Filter name, class, category, model"><select id="plancategory"><option value="">All categories</option><option>Crafting</option><option>First hour</option><option>Fishing</option><option>Cutting tools</option><option>Storage</option><option>Materials</option><option>Cooking</option></select><label><input type="checkbox" id="planwiki"> Include verified wiki pairs for regeneration</label><select id="plansource"><option value="all">All sources</option><option value="vanilla">Official DayZ</option><option value="custom">Custom</option></select><button id="planall">Select visible</button> <button id="plannone">Deselect visible</button><div id="planlist" style="max-height:50vh;overflow:auto"></div><p><button id="planrender" disabled>Render selected</button> <button id="planclose">Close</button></p><details><summary>Unresolved classes</summary><pre id="planunresolved" style="white-space:pre-wrap"></pre></details></dialog><dialog id="logdialog" style="width:min(900px,92vw)"><button id="closelog" title="Close the log popup without stopping the renderer.">Close log</button><h3>Render output</h3><pre id="renderlog" style="max-height:65vh;overflow:auto;white-space:pre-wrap"></pre></dialog><dialog id="itemdialog"><button id="close" title="Close the item preview. Unsaved camera or visibility changes are not queued.">Close</button> <button id="prev" title="Open the previous item in the current filtered gallery.">Previous</button> <button id="next" title="Open the next item in the current filtered gallery.">Next</button><h3 id="name"></h3><div class="review-pair"><div><h4>Rendered thumbnail</h4><img id="large"></div><div><h4>Interactive 3D preview</h4><model-viewer id="viewer" camera-controls disable-pan interaction-prompt="none" field-of-view="auto" class="review-viewer"></model-viewer><div class="buttons" style="margin-top:8px"><button id="zoomout" type="button" title="Zoom out in the 3D preview only" disabled>− Zoom</button><button id="fitview" type="button" title="Restore the default close framing without changing the selected angles or roll" disabled>Fit model</button><button id="zoomin" type="button" title="Zoom in in the 3D preview only" disabled>+ Zoom</button></div><p id="previewstatus" class="muted" aria-live="polite"></p></div></div><div id="actions"></div><div id="modelactions"></div><p class="muted">Orbit and zoom freely. Preview changes are not saved unless you explicitly save a render view or appearance state.</p><button id="openfolder" title="Open the actual local output directory containing this item's PNG, GLB and render report.">Open output folder</button> <button id="orient" title="Inspect the 3D model, review materials and adjust camera angles or geometry visibility.">Show render orientation &amp; geometry tools</button><section id="editor" hidden><div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center"><div><label>Azimuth ° <input id="theta" title="Azimuth: horizontal orbit around the model, in degrees." type="number" step="0.1" value="45"></label><br><label>Polar angle ° <input id="phi" title="Polar angle: orbit from above toward below the model, restricted to 0.1–179.9 degrees." type="number" min="0.1" max="179.9" step="0.1" value="65"></label><br><label>Roll ° <input id="roll" title="Rotate the model around the viewing axis without rotating the viewport; −180 to 180 degrees." type="number" min="-180" max="180" step="0.1" value="0"></label><br><button id="rollminus" title="Subtract 90 degrees from the preview roll; does not save or render.">Roll −90°</button><button id="rollplus" title="Add 90 degrees to the preview roll; does not save or render.">Roll +90°</button><br><button id="applynumbers" title="Apply the entered camera angles to the preview without saving or rendering.">Apply numbers</button><button id="copyview" title="Copy the three camera angles for reuse during this reviewer session.">Copy angles</button><button id="pasteview" title="Apply previously copied angles to this preview without saving.">Paste angles</button><button id="samegeometry" title="Save these angles and queue all rendered appearances sharing this source model path. Replaces their PNG approval decisions.">Queue same model orientations</button><label><input id="opaque" title="Temporarily suppress material transparency for inspection. Turn off before approving the original 3D model." type="checkbox"> Solid preview (ignore material transparency)</label><p>Drag to orbit, adjust roll to make the item upright. Solid preview affects this editor only.</p><button id="saveview" title="Save the camera angles for this appearance and mark it for rerendering. Does not start rendering or save geometry visibility.">Save view &amp; queue rerender</button><button id="resetview" title="Restore the camera angles from the last completed render report.">Reset view</button><p id="viewstatus"></p><p id="materialinfo"></p><fieldset><legend>Geometry &amp; appearance states</legend><div id="components"></div><button id="showallparts" title="Restore visibility of all named geometry selections in the preview.">Show all</button> <input id="statelabel" title="Enter a unique name for the new appearance, such as Packed or Unpacked." placeholder="State name (e.g. Packed)" maxlength="60"> <button id="savestate" title="Save the hidden selections and current camera angles as a separate appearance. The new state is queued for Render queued items. The original remains unchanged.">Save new state</button><p id="stateinfo" class="muted"></p></fieldset></div></div></section><section id="info" class="report" aria-label="Render information"></section></dialog>
<script type="module" src="/viewer.js"></script><script>
let rows=[], visible=[], current=null; const $=id=>document.getElementById(id), main=document.querySelector('main'), dialog=$('itemdialog');
const node=(tag,t)=>{let n=document.createElement(tag);if(t!==undefined)n.textContent=t;return n};
function matches(r){let f=$('filter').value,q=$('query').value.toLowerCase(),w=$('wikifilter').value;let queued=r.alpha_queued||r.decision==='rerender'||r.model_decision==='rerender';if(w==='hide'&&r.on_wiki&&!queued||w==='only'&&!r.on_wiki)return false;return (f==='all'||(f==='alpha'?r.alpha_hits?.length:f==='alpha-queued'?r.alpha_queued:f==='reference'?r.reference_only:f==='warning'?r.status==='needs-review'||r.status==='failed':f.startsWith('model-')?r.model_decision===f.slice(6):r.decision===f&&!r.reference_only))&&[r.id,r.base_id,r.name,r.category,...(r.categories||[]),...r.aliases,r.group_label,r.custom_label,r.representation].join(' ').toLowerCase().includes(q)}
function buttons(r){let d=node('div');d.className='buttons';if(r.wiki_only){d.append(node('span','Wiki asset · view only'));return d;}if(r.status==='awaiting-state-render'){d.append(node('span','Saved state — queued'));return d;}if(r.alpha_hits?.length){
  const b=node('button',r.alpha_queued?'Unqueue alpha repair':'Queue alpha repair');
  b.title=r.alpha_hits.map(h=>h.source+' - '+h.zero+' transparent DXT1 pixels exported opaque').join('\\n');
  b.onclick=()=>save([{id:r.id,alpha_queue:!r.alpha_queued,model_fingerprint:r.model_fingerprint}]);
  d.append(b);
}for(let [v,l] of [['approved','Approve PNG'],['reject','Reject PNG'],['rerender','Rerender'],['pending','Reset']]){let b=node('button',l);b.title={approved:'Approve this PNG thumbnail only, tied to its current file hash.',reject:'Reject this PNG thumbnail without changing its 3D approval.',rerender:'Queue this appearance for regeneration; does not start rendering.',pending:'Clear this PNG review decision without deleting files.'}[v];b.disabled=v==='approved'&&(!r.image||r.reference_only);b.onclick=()=>save([{id:r.id,decision:v,fingerprint:r.fingerprint}]);d.append(b)}let ref=node('button',r.reference_only?'Restore release eligibility':'Reference only');ref.title='Keep this model for editing, but exclude its PNG and GLB from wiki release.';ref.onclick=()=>save([{id:r.id,reference_only:!r.reference_only}]);d.append(ref);if(!r.reference_only){let primary=node('button',r.primary?'Primary appearance ✓':'Set as primary');primary.title='Choose the default appearance for this item; independent PNG and GLB approval is still required.';primary.disabled=r.primary;primary.onclick=()=>save([{id:r.id,primary:true}]);d.append(primary)}let edit=node('button','Edit appearance');edit.onclick=()=>{let group=prompt('Local appearance group (empty = automatic)',r.group_label||'');if(group===null)return;let label=prompt('Appearance label (empty = automatic)',r.custom_label||'');if(label===null)return;save([{id:r.id,group_label:group,custom_label:label}])};d.append(edit);return d}
function approvalBlock(r){if(r.reference_only)return "Reference-only appearance";if(!r.model)return "No GLB file";if($("opaque").checked||hiddenParts.size)return "Restore original material and geometry visibility first";return ""}
function modelButtons(r){let d=node("div");d.className="buttons";for(let [v,l] of [["approved","Approve 3D"],["reject","Reject 3D"],["rerender","Queue 3D rerender"],["pending","Reset 3D"]]){let b=node("button",l);b.title={approved:"Approve the original GLB at its current file hash. Solid preview and hidden parts must be off.",reject:"Reject this GLB without changing its PNG approval.",rerender:"Queue regeneration of this appearance (currently both PNG and GLB).",pending:"Clear this GLB review decision without deleting files."}[v];b.disabled=!r.model||(v==="approved"&&!!approvalBlock(r));if(v==="approved"){b.title=approvalBlock(r)||"Approve the current GLB after inspection";}b.onclick=()=>{if(v==="approved"&&!viewer.model&&!confirm("The 3D preview is not loaded. Approve the GLB only if you have inspected it separately?"))return;save([{id:r.id,model_decision:v,model_fingerprint:r.model_fingerprint}]);};d.append(b)}return d}
let rendering=false;
let collapsedGroups=new Set();
$('groupgallery').onchange=()=>draw();
function draw(){let n=rows.filter(r=>r.alpha_queued||r.decision==='rerender'||r.model_decision==='rerender').length;$('renderqueue').textContent='Render queued items ('+n+')';$('renderqueue').disabled=rendering||!n;$('stageapproved').disabled=rendering;$('bulk3d').disabled=rendering;$('rendernew').disabled=rendering;$('sourcesettings').disabled=rendering;const alphaFilter=$('filter').value==='alpha';
$('queuevisible').disabled=rendering||$('filter').value==='alpha-queued';
$('queuevisible').textContent=alphaFilter?'Queue visible alpha repairs':'Queue visible for rerender';
$('queuevisible').title=alphaFilter?'Queue visible candidates and preserve existing approval hashes.':'Queue visible thumbnails for rerender. Replaces their PNG approvals.';
visible=rows.filter(matches);main.replaceChildren();$('counts').textContent=visible.length+' visible / '+rows.length+' total · '+rows.filter(r=>r.on_wiki).length+' on wiki · '+rows.filter(r=>r.decision==='approved').length+' approved · '+rows.filter(r=>r.decision==='pending').length+' unreviewed';let sections=new Map();for(let r of visible){let c=node('article');c.className='card';c.dataset.state=r.reference_only?'reference':r.decision==='approved'&&r.model_decision!=='approved'?'partial':r.decision;if(r.image){let im=node('img');im.src=r.image;im.alt=r.name;im.loading='lazy';im.onclick=()=>open(r);c.append(im)}c.append(node('h3',r.custom_label||r.name),node('div',(r.wiki_only?r.base_id:r.id)+' · '+(r.representation||'inventory')),node('p',r.status+' · PNG: '+r.decision+' · 3D: '+r.model_decision+(r.on_wiki?' · ON LOCAL WIKI':'')+(r.private_asset?' · PRIVATE':'')+(r.reference_only?' · REFERENCE ONLY':'')+(r.primary?' · PRIMARY':'')),buttons(r));if(!$('groupgallery').checked){main.append(c);continue}let key=r.group_label||r.base_id;if(!sections.has(key)){let section=node('details');section.style.gridColumn='1 / -1';section.open=!collapsedGroups.has(key);section.ontoggle=()=>{if(section.open)collapsedGroups.delete(key);else collapsedGroups.add(key)};let summary=node('summary',key+' ('+visible.filter(x=>(x.group_label||x.base_id)===key).length+')');let inner=node('div');inner.style.cssText='display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px';section.append(summary,inner);main.append(section);sections.set(key,inner)}sections.get(key).append(c)}}
function showReport(r){
 const box=$('info'),d=r.details||{},q=d.quality||{},o=d.thumbnail_orientation,device=q.render_device||{};
 box.replaceChildren();
 const badges=node('div');badges.className='report-badges';
 function badge(text,tone){const b=node('span',text);b.className='report-badge '+(tone||'');badges.append(b);}
 badge('Render: '+r.status,r.status==='rendered'?'good':r.status==='failed'?'bad':'caution');
 badge('PNG: '+r.decision,r.decision==='approved'?'good':'');
 badge('3D: '+r.model_decision,r.model_decision==='approved'?'good':'');
 if(r.on_wiki)badge('Matches local wiki PNG and GLB','good');
 if(r.private_asset)badge('Private · not cleared for publication','caution');
 if(r.reference_only)badge('Reference only','caution');
 if(r.primary)badge('Primary appearance','good');
 box.append(badges);
 const dims=x=>Array.isArray(x)?x.join(' × '):'Unknown';
 const number=x=>typeof x==='number'?Number(x.toFixed(2)).toString():'Unknown';
 function fields(target,values){
  const dl=node('dl');
  for(const [key,value] of values){if(value===undefined||value===null||value==='')continue;dl.append(node('dt',key),node('dd',String(value)));}
  if(dl.children.length)target.append(dl);
 }
 function section(title){const details=node('details');details.append(node('summary',title));box.append(details);return details;}
 function items(target,values,empty){if(!values?.length){target.append(node('p',empty));return;}const ul=node('ul');for(const value of values)ul.append(node('li',String(value)));target.append(ul);}
 fields(box,[['Class',r.id],['Category',r.category],['Source model',r.model_path||d.model_path],['Render resolution',q.resolution?.replace(/x/g,' × ')],['Samples',q.cycles_samples],['Render device',[device.backend,...(Array.isArray(device.devices)?device.devices:[])].filter(Boolean).join(' · ')],['Render time',typeof q.render_seconds==='number'?number(q.render_seconds)+' s':null]]);
 const warnings=d.warnings||[],missing=d.missing_assets||[];
 if(warnings.length||missing.length||d.error){
  const panel=section('Warnings and missing assets ('+(warnings.length+missing.length+(d.error?1:0))+')');panel.open=true;
  if(d.error)panel.append(node('p',d.error));
  items(panel,warnings,'No render warnings recorded.');items(panel,missing,'No missing assets recorded.');
 }else if(Array.isArray(d.warnings)&&Array.isArray(d.missing_assets)){const msg=node('p','No render warnings or missing assets.');msg.className='report-message';box.append(msg);}
 if(r.alpha_hits?.length){
  const panel=section('Possible lost cutout transparency');panel.open=true;
  items(panel,r.alpha_hits.map(h=>h.source+' - '+h.zero+' transparent DXT1 pixels, exported OPAQUE. Inspect UV coverage before queuing.'));
 }
 if(d.material_decisions?.length){
  const panel=section('Material transparency');
  for(const m of d.material_decisions){
   const g=d.glb_materials?.find(x=>x.name===m.name);
   fields(panel,[['Material',m.name],['Faces',m.faces],['Source',m.texture],['Shader',m.pixel_shader],
    ['Decision',m.mode+' ('+m.reason+')'],['Export',g?g.mode+(g.cutoff!=null?' at '+g.cutoff:'')+(g.doubleSided?' double sided':''):'Missing']]);
  }
 }
 const textures=d.texture_diagnostics||[];
 if(textures.length){
  const panel=section('Textures ('+textures.length+')'),scroll=node('div');scroll.className='report-scroll';
  const table=node('table'),head=node('thead'),tr=node('tr');
  for(const label of ['Texture / source','Original mip','Decoded','File size'])tr.append(node('th',label));
  head.append(tr);table.append(head);const body=node('tbody');
  for(const t of textures){
   const row=node('tr'),name=node('td'),path=t.requested||t.resolved||'Unknown';
   name.append(node('strong',path.split(/[\\\\/]/).pop()),node('br'));
   const sub=node('span',path);sub.className='texture-path';name.append(sub,node('br'),node('small',t.colorspace||''));row.append(name);
   if(t.alpha)name.append(node('br'),node('small',t.format+' / FLAG '+(t.flags??'absent')+' / pixels: '+t.alpha.zero+' transparent, '+t.alpha.fractional+' partial, '+t.alpha.opaque+' opaque'));
   for(const value of [dims(t.first_mip_size),dims(t.decoded_size),typeof t.source_bytes==='number'?(t.source_bytes/1024).toFixed(1)+' KiB':'Unknown']){const cell=node('td',value);cell.className='texture-size';row.append(cell);}
   if(t.first_mip_size?.some((v,n)=>v>(t.decoded_size?.[n]??Infinity))){row.lastChild.append(node('br'),node('strong','Reduced resolution'));}
   body.append(row);
  }
  table.append(body);scroll.append(table);panel.append(scroll);
  const comparable=textures.filter(t=>t.first_mip_size?.length===2&&t.decoded_size?.length===2);
  if(comparable.length){const count=comparable.filter(t=>t.first_mip_size.every((v,n)=>v===t.decoded_size[n])).length;panel.append(node('p',count+' of '+comparable.length+' comparable textures decoded at original mip dimensions.'));}
 }
 const overrides=d.hidden_selection_overrides||[];
 if(overrides.length){const panel=section('Texture and material overrides ('+overrides.length+')');for(const v of overrides){fields(panel,[['Selection',v.selection],['Texture',v.texture],['Material',v.material],['Affected faces',v.faces]]);}}
 const geometry=Object.entries(d.geometry_selections||{});
 if(geometry.length||(d.hidden_components||[]).length){const panel=section('Geometry and appearance');fields(panel,[['Named selections',geometry.length],['Hidden selections',(d.hidden_components||[]).join(', ')||'None']]);items(panel,geometry.map(([name,count])=>name+' — '+count+' faces'),'No named selections recorded.');}
 if(o||d.viewer_camera_orbit||Object.keys(q).length){const panel=section('Camera and render settings');fields(panel,[['Azimuth',o?number(o.theta)+'°':null],['Polar angle',o?number(o.phi)+'°':null],['Roll',o?number(o.roll)+'°':null],['Camera',q.camera],['Viewer orbit',d.viewer_camera_orbit],['Frame padding',q.frame_padding],['Denoising',typeof q.denoising==='boolean'?(q.denoising?'Enabled':'Disabled'):null],['Background',typeof q.transparent_background==='boolean'?(q.transparent_background?'Transparent':'Opaque'):null]]);}
 if(r.private_asset||d.private_vanilla_dependencies?.length){const panel=section('Private source dependencies ('+(d.private_vanilla_dependencies||[]).length+')');panel.append(node('p',d.publication||'Contains private source assets; not cleared for publication.'));items(panel,d.private_vanilla_dependencies,'No dependency paths recorded.');}
 const raw=section('Full technical report (JSON)');const copy=node('button','Copy JSON');copy.type='button';copy.onclick=async()=>{try{await navigator.clipboard.writeText(JSON.stringify(d,null,2));copy.textContent='Copied';}catch(e){alert('Could not copy: '+e.message);}};raw.append(copy,node('pre',JSON.stringify(d,null,2)));
}
function open(r){if(viewer.model){hiddenParts.clear();$('opaque').checked=false;previewAlpha();}hiddenParts.clear();$('editor').hidden=true;$('opaque').checked=false;$('orient').disabled=!r.model||r.wiki_only;$('openfolder').disabled=!!r.wiki_only;current=r;$('name').textContent=r.name;$('large').src=r.image||'';showReport(r);$('actions').replaceChildren(buttons(r));if(!dialog.open)dialog.showModal();loadPreview(r);}
async function loadPreview(r){
 $('previewstatus').textContent=r.model?'Loading model…':'No 3D model available';
 $('modelactions').replaceChildren();zoomControls(false);viewer.removeAttribute('src');modelControls();
 if(!r.model)return;
 if(!customElements.get('model-viewer'))await Promise.race([customElements.whenDefined('model-viewer'),new Promise(resolve=>setTimeout(resolve,3000))]);
 if(current?.id!==r.id||!dialog.open)return;
 if(!customElements.get('model-viewer')){$('previewstatus').textContent='Local model-viewer bundle unavailable.';return;}
 originalAlpha=new Map();originalColors=new Map();viewer.src=r.model;setView();modelControls();componentControls();
}
function step(n){let list=visible.filter(r=>r.image),i=list.findIndex(r=>r.id===current?.id);if(list.length)open(list[(i+n+list.length)%list.length])}
async function save(changes){if(rendering)return;try{let res=await fetch('/decisions',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(changes)});if(!res.ok)throw Error(await res.text());rows=await res.json();$('error').textContent='';draw();if(dialog.open){let r=rows.find(r=>r.id===current.id);if(r){current=r;showReport(r);$('actions').replaceChildren(buttons(r));modelControls()}}}catch(e){$('error').textContent=e.message;alert(e.message)}}
$('openfolder').onclick=async()=>{try{let res=await fetch('/open-folder',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:current.id})});if(!res.ok)throw Error(await res.text())}catch(e){alert(e.message)}};
$('query').oninput=draw;$('filter').onchange=draw;$('wikifilter').onchange=draw;$('close').onclick=()=>dialog.close();$('prev').onclick=()=>step(-1);$('next').onclick=()=>step(1);
$('queuevisible').onclick=()=>{
 if(['alpha','alpha-queued'].includes($('filter').value)){
  const candidates=visible.filter(r=>r.alpha_hits?.length&&!r.alpha_queued);
  if(candidates.length&&confirm('Queue alpha repair for '+candidates.length+' visible candidates? Current approvals remain tied to their file hashes.'))
   save(candidates.map(r=>({id:r.id,alpha_queue:true,model_fingerprint:r.model_fingerprint})));
  return;
 }
 let batch=visible.filter(r=>r.image&&!r.wiki_only);if(batch.length&&confirm('Queue '+batch.length+' visible items? This replaces their PNG approval decisions.'))save(batch.map(r=>({id:r.id,decision:'rerender',fingerprint:r.fingerprint})))};
$('stageapproved').onclick=async()=>{if(!confirm('Stage all eligible independently approved PNG and GLB pairs into the local wiki? Private and unverified assets will be skipped. Nothing is pushed to GitHub.'))return;try{let res=await fetch('/stage',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});if(!res.ok)throw Error(await res.text());let r=await res.json();rows=await (await fetch('/rows')).json();draw();alert('Staged '+r.staged.length+' appearances.\\n'+r.skipped.map(x=>x.id+': '+x.reason).join('\\n')+'\\nInspect local Git changes before committing.')}catch(e){alert(e.message)}};
$('bulk').onclick=()=>{let batch=visible.filter(r=>r.image&&!r.reference_only&&r.decision==='pending'&&r.status==='rendered');if(batch.length&&confirm('Approve '+batch.length+' visible clean thumbnails?'))save(batch.map(r=>({id:r.id,decision:'approved',fingerprint:r.fingerprint})))};
$('bulk3d').onclick=()=>{const batch=visible.filter(r=>r.image&&r.model&&!r.reference_only&&r.status==='rendered'&&r.decision==='approved'&&r.model_decision==='pending'&&!(r.details?.warnings||[]).length&&!(r.details?.missing_assets||[]).length);if(!batch.length){alert('No visible clean PNG-approved appearances with pending 3D approval.');return;}if(confirm('Approve '+batch.length+' 3D models? Confirm you have inspected these models. Private assets remain private.'))save(batch.map(r=>({id:r.id,model_decision:'approved',model_fingerprint:r.model_fingerprint})));};
const viewer=$('viewer');
// Use model-viewer's aspect-aware framing. Its 30° default FOV avoids
// the old 1° FOV / 12° minimum mismatch that made objects look tiny.
const REVIEW_FIT='90%';
function fitPreview(){
  const o=numbers();
  // Both values resolve to the default 30° framed FOV. Alternating
  // them resets a user-adjusted zoom even if the prior value is unchanged.
  viewer.fieldOfView=viewer.fieldOfView==='auto'?'30deg':'auto';
  viewer.cameraOrbit=o.theta+'deg '+o.phi+'deg '+REVIEW_FIT;
  viewer.jumpCameraToGoal();
  applyRoll();
}
function zoomControls(ready){for(const id of ['zoomout','fitview','zoomin'])$(id).disabled=!ready;}
$('zoomout').onclick=()=>viewer.zoom(-3);
$('zoomin').onclick=()=>viewer.zoom(3);
$('fitview').onclick=()=>{try{fitPreview()}catch(e){alert(e.message)}};
// glTF Y-up camera direction; rotate geometry opposite the Blender camera roll.
// model-viewer 4.1.0 uses Euler(pitch,yaw,roll,'YXZ').
function applyRoll(){
  const t=Number($('theta').value)*Math.PI/180,p=Number($('phi').value)*Math.PI/180,a=-Number($('roll').value)*Math.PI/180;
  if(![t,p,a].every(Number.isFinite))return;
  const x=Math.sin(p)*Math.sin(t),y=Math.cos(p),z=Math.sin(p)*Math.cos(t);
  const c=Math.cos(a),h=Math.sin(a),d=1-c;
  const m13=x*z*d+y*h,m21=y*x*d+z*h,m22=c+y*y*d,m23=y*z*d-x*h,m33=c+z*z*d,m31=z*x*d-y*h,m11=c+x*x*d;
  const pitch=Math.asin(Math.max(-1,Math.min(1,-m23)));
  const yaw=Math.abs(m23)<0.9999999?Math.atan2(m13,m33):Math.atan2(-m31,m11);
  const roll=Math.abs(m23)<0.9999999?Math.atan2(m21,m22):0;
  viewer.orientation=[roll,pitch,yaw].map(v=>(v*180/Math.PI)+'deg').join(' ');
}
let originalAlpha=new Map(), originalColors=new Map(), hiddenParts=new Set();
function previewAlpha(){
  if(!viewer.model)return;
  for(const m of viewer.model.materials){
    if(!originalAlpha.has(m))originalAlpha.set(m,m.getAlphaMode());
    const groups=current?.details.geometry_partitions?.[m.name]||[];
    const hide=groups.some(g=>hiddenParts.has(g));
    const pbr=m.pbrMetallicRoughness;
    if(!originalColors.has(m))originalColors.set(m,Array.from(pbr.baseColorFactor));
    const color=originalColors.get(m).slice();if(hide)color[3]=0;
    pbr.setBaseColorFactor(color);
    m.setAlphaMode(hide?'BLEND':$('opaque').checked?'OPAQUE':originalAlpha.get(m));
  }
}
function componentControls(){let box=$('components');box.replaceChildren();let groups=current?.details.geometry_selections||{},parts=current?.details.geometry_partitions||{};let ready=Object.keys(parts).length>0&&viewer.model?.materials.some(m=>Object.hasOwn(parts,m.name));$('savestate').disabled=!ready||!hiddenParts.size;$('showallparts').disabled=!ready;$('stateinfo').textContent=ready?'Uncheck selections to hide their complete faces. Selections can overlap. Save each appearance separately.':'No interactive partitions. Queue this base model for rerender using the updated renderer first.';for(let [name,count] of Object.entries(groups)){let label=node('label'),input=node('input');input.type='checkbox';input.title="Toggle complete faces belonging to "+name+". Named selections may overlap.";input.checked=!hiddenParts.has(name);input.disabled=!ready;input.onchange=()=>{if(input.checked)hiddenParts.delete(name);else hiddenParts.add(name);previewAlpha();modelControls();componentControls()};label.append(input,document.createTextNode(name+' ('+count+' faces)'));box.append(label,node('br'))}};
$('showallparts').onclick=()=>{hiddenParts.clear();previewAlpha();modelControls();componentControls()};
$('savestate').onclick=async()=>{try{let label=$('statelabel').value.trim();if(!label)throw Error('Enter a state name');let res=await fetch('/state',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:current.id,label,replace:rows.some(r=>r.id===current.id+'--state-'+label.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,''))&&confirm('Replace existing saved state?'),hidden_components:[...hiddenParts],orientation:applyNumbers()})});if(!res.ok)throw Error(await res.text());let result=await res.json();$('stateinfo').textContent='Saved '+result.id+'. Queued as a separate appearance. Close preview and click Render queued items.';$('statelabel').value='';rows=await (await fetch('/rows')).json();draw()}catch(e){alert(e.message)}};
function modelControls(){if(!current)return;if(current.wiki_only){$('modelactions').replaceChildren(node('span','Existing wiki model · view only'));return;}const controls=modelButtons(current);const both=node('button','Approve both');both.disabled=!!(approvalBlock(current)||!current.image);both.title=approvalBlock(current)||(!current.image?'No PNG file':'Approve both current files after inspection');both.onclick=()=>{if(!viewer.model&&!confirm('The 3D preview is not loaded. Approve both only if you have inspected the GLB separately?'))return;save([{id:current.id,decision:'approved',fingerprint:current.fingerprint},{id:current.id,model_decision:'approved',model_fingerprint:current.model_fingerprint}]);};controls.prepend(both);$('modelactions').replaceChildren(controls);$('materialinfo').textContent=viewer.model?viewer.model.materials.map(m=>m.name+': '+(originalAlpha.get(m)||m.getAlphaMode())).join(' | '):''}
viewer.addEventListener('load',()=>{if(!current||!current.model)return;setView();zoomControls(true);$('previewstatus').textContent='Drag to orbit · scroll or pinch to zoom · Fit model restores framing';originalAlpha=new Map();originalColors=new Map();previewAlpha();modelControls();componentControls()});
$('opaque').onchange=()=>{previewAlpha();modelControls()};
function setView(){let o=current.orientation||current.details.thumbnail_orientation;let a=(current.details.viewer_camera_orbit||'45deg 65deg').split(' ');$('theta').value=o?.theta??parseFloat(a[0]);$('phi').value=Math.max(0.1,Math.min(179.9,o?.phi??parseFloat(a[1])));$('roll').value=o?.roll||0;fitPreview();}
$('orient').onclick=()=>{$('editor').hidden=!$('editor').hidden;$('orient').textContent=$('editor').hidden?'Show render orientation & geometry tools':'Hide render orientation & geometry tools';$('viewstatus').textContent='Only Save view & queue rerender or Save new state persists changes.';componentControls();};
dialog.addEventListener('close',()=>{viewer.removeAttribute('src');current=null;});
viewer.addEventListener('error',()=>{zoomControls(false);$('previewstatus').textContent='3D model could not be loaded.';modelControls();});
$('roll').oninput=()=>applyRoll();
for(const [id,delta] of [['rollminus',-90],['rollplus',90]])$(id).onclick=()=>{$('roll').value=((Number($('roll').value)+delta+540)%360)-180;applyRoll()};
$('resetview').onclick=()=>{let a=(current.details.viewer_camera_orbit||'45deg 65deg 100%').split(' ');$('theta').value=parseFloat(a[0]);$('phi').value=parseFloat(a[1]);$('roll').value=current.details.thumbnail_orientation?.roll||0;fitPreview();};
function numbers(){let o={theta:Number($('theta').value),phi:Number($('phi').value),roll:Number($('roll').value)};if(!['theta','phi','roll'].every(k=>$(k).value.trim()!==''&&Number.isFinite(o[k]))||o.phi<0.1||o.phi>179.9||Math.abs(o.roll)>180)throw Error('Enter valid angles: polar 0.1–179.9, roll −180–180.');return o}
function applyNumbers(){let o=numbers();const radius=viewer.getCameraOrbit()?.radius;viewer.cameraOrbit=o.theta+'deg '+o.phi+'deg '+(Number.isFinite(radius)&&radius>0?radius+'m':REVIEW_FIT);viewer.jumpCameraToGoal();applyRoll();return o}
viewer.addEventListener('camera-change',e=>{if(e.detail.source!=='user-interaction')return;let o=viewer.getCameraOrbit();$('theta').value=(o.theta*180/Math.PI).toFixed(2);$('phi').value=Math.max(0.1,Math.min(179.9,o.phi*180/Math.PI)).toFixed(2);applyRoll()});
let copied=null;
$('applynumbers').onclick=()=>{try{applyNumbers()}catch(e){alert(e.message)}};
$('copyview').onclick=()=>{try{copied=numbers();$('viewstatus').textContent='Angles copied for this session.'}catch(e){alert(e.message)}};
$('pasteview').onclick=()=>{if(!copied)return;for(let k of ['theta','phi','roll'])$(k).value=copied[k];applyNumbers()};
$('saveview').onclick=()=>{try{if(hiddenParts.size)throw Error('Geometry is hidden. Use Save new state to save visibility and orientation together, or Show all before changing the original.');let o=applyNumbers();save([{id:current.id,decision:'rerender',fingerprint:current.fingerprint,orientation:o}])}catch(e){alert(e.message)}};
$('samegeometry').onclick=()=>{try{if(hiddenParts.size)throw Error('Save the selected geometry as a new state first.');let o=applyNumbers();let batch=rows.filter(r=>!r.wiki_only&&r.model&&r.image&&r.model_path&&r.model_path.toLowerCase()===current.model_path.toLowerCase()&&!r.id.includes('--state-'));if(confirm('Queue '+batch.length+' appearances sharing this model? Existing approvals will be replaced.'))save(batch.map(r=>({id:r.id,decision:'rerender',fingerprint:r.fingerprint,orientation:o})))}catch(e){alert(e.message)}};
document.addEventListener('keydown',e=>{if($('logdialog').open||!dialog.open||!current||e.ctrlKey||e.altKey||e.metaKey||!$('editor').hidden||e.composedPath().some(n=>n===viewer||['INPUT','TEXTAREA','SELECT','BUTTON'].includes(n.tagName)))return;let v={a:'approved',r:'reject',f:'rerender'}[e.key.toLowerCase()];if(v){e.preventDefault();if(current.wiki_only)return;if(v!=='approved'||(current.image&&!current.reference_only))save([{id:current.id,decision:v,fingerprint:current.fingerprint}])}else if(e.key==='ArrowRight')step(1);else if(e.key==='ArrowLeft')step(-1)});
async function startRender(missing,selected=null){if(!confirm((selected?`Render ${selected.length} selected appearances`:missing?'Discover and render missing custom and explicit vanilla appearances, plus queued corrections':'Render all queued items')+' using '+$('device').value.toUpperCase()+'?'))return;try{rendering=true;draw();let res=await fetch('/render',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({device:$('device').value,missing,selected})});if(!res.ok)throw Error(await res.text());pollRender()}catch(e){rendering=false;draw();alert(e.message)}}
$('renderqueue').onclick=()=>startRender(false);
async function sourceRequest(action, extra={}){let res=await fetch('/sources',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,...extra})});if(!res.ok)throw Error(await res.text());return res.json()}
function showSource(s){$('sourcepath').value=s.path||'';$('sourceinfo').textContent=s.message||'';showRender(s.render)}
$('sourcesettings').onclick=async()=>{if(rendering)return;$('sourcedialog').showModal();try{showSource(await sourceRequest('status'))}catch(e){$('sourceinfo').textContent=e.message}};
$('sourceclose').onclick=()=>$('sourcedialog').close();
$('sourcebrowse').onclick=async()=>{try{let r=await sourceRequest('browse');if(r.chosen)$('sourcepath').value=r.chosen}catch(e){$('sourceinfo').textContent=e.message}};
async function saveSource(reindex){try{$('sourcesave').disabled=$('sourceindex').disabled=$('sourcebrowse').disabled=true;let s=await sourceRequest(reindex?'index':'save',{path:$('sourcepath').value});showSource(s);if(reindex){rendering=true;draw();pollRender();$('sourcedialog').close();$('logdialog').showModal()}}catch(e){$('sourceinfo').textContent=e.message}finally{$('sourcesave').disabled=$('sourceindex').disabled=$('sourcebrowse').disabled=false}}
$('sourcesave').onclick=()=>saveSource(false);$('sourceindex').onclick=()=>saveSource(true);
let planned=[],chosen=new Set();
function planVisible(){let q=$('planquery').value.toLowerCase(),src=$('plansource').value;let tag=$('plancategory').value;return planned.filter(r=>(!r.published||$('planwiki').checked)&&(!tag||r.categories.includes(tag))&&(src==='all'||r.source===src)&&[r.id,r.name,r.category,...r.categories,...r.aliases,r.model].join(' ').toLowerCase().includes(q));}
function drawPlan(){let list=$('planlist');list.replaceChildren();for(let r of planVisible()){let line=node('label');line.style.cssText='display:block;padding:8px;border-bottom:1px solid #666';let box=node('input');box.type='checkbox';box.checked=chosen.has(r.id);box.onchange=()=>{if(box.checked)chosen.add(r.id);else chosen.delete(r.id);updatePlanCount()};line.append(box,document.createTextNode(' '+r.name+' · '+r.id+' · '+r.source+' · '+r.representation+' · '+(r.published?'on wiki · regenerate':r.status)));let detail=node('small',r.model);detail.style.display='block';line.append(detail);list.append(line)}updatePlanCount()}
function updatePlanCount(){$('planrender').disabled=!chosen.size;$('planrender').textContent='Render selected ('+chosen.size+')'}
$('plancategory').onchange=drawPlan;
$('planwiki').onchange=()=>{if(!$('planwiki').checked)for(const r of planned)if(r.published)chosen.delete(r.id);drawPlan()};
$('planquery').oninput=drawPlan;$('plansource').onchange=drawPlan;$('planall').onclick=()=>{planVisible().forEach(r=>chosen.add(r.id));drawPlan()};$('plannone').onclick=()=>{planVisible().forEach(r=>chosen.delete(r.id));drawPlan()};$('planclose').onclick=()=>$('plandialog').close();
$('planrender').onclick=()=>{let ids=[...chosen];$('plandialog').close();startRender(false,ids)};
$('rendernew').onclick=async()=>{planned=[];chosen.clear();$('planwiki').checked=false;drawPlan();$('planunresolved').textContent='';$('planstatus').textContent='Discovering catalog appearances…';$('plandialog').showModal();try{let res=await fetch('/discover',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});if(!res.ok)throw Error(await res.text());let data=await res.json();planned=[...data.jobs,...data.verified];$('planstatus').textContent=planned.filter(r=>!r.published).length+' missing candidates; none selected by default.';$('planunresolved').textContent=data.unresolved.map(x=>x.id+' ('+x.parent+')').join('\\n');drawPlan()}catch(e){$('planstatus').textContent=e.message}};
$('showlog').onclick=()=>{$('logdialog').showModal();$('renderlog').scrollTop=$('renderlog').scrollHeight};$('closelog').onclick=()=>$('logdialog').close();
function showRender(r){$('vanillastatus').textContent=r.vanilla_available?'Vanilla source mounted for renders':r.vanilla_configured?'Vanilla source invalid':'Vanilla source not configured';let p=$('renderprogress');p.max=r.total||1;if(r.running&&!r.total)p.removeAttribute('value');else p.value=r.completed||0;$('renderstatus').textContent=(r.total?r.completed+'/'+r.total+' queued · ':'')+r.message;$('renderlog').textContent=r.log;if($('logdialog').open)$('renderlog').scrollTop=$('renderlog').scrollHeight}
async function pollRender(){try{let res=await fetch('/render-status');if(!res.ok)throw Error('Cannot read render status');let r=await res.json();showRender(r);rendering=r.running;if(rendering){setTimeout(pollRender,1000)}else{rows=await (await fetch('/rows')).json();draw();if(dialog.open)dialog.close()}}catch(e){$('renderstatus').textContent=e.message;setTimeout(pollRender,2000)}}
fetch('/render-status').then(r=>r.json()).then(r=>{showRender(r);if(r.running){rendering=true;draw();pollRender()}});
fetch('/rows').then(r=>{if(!r.ok)throw Error('Unable to load manifest');return r.json()}).then(r=>{rows=r;draw()}).catch(e=>$('error').textContent=e.message);
</script>"""

def serve(root, port):
    root = root.resolve()
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    store = root / "thumbnail-review.json"
    decisions = json.loads(store.read_text(encoding="utf-8")) if store.exists() else {}
    rows = []
    images = {}
    folders = {}
    models = {}
    wiki_files = {}
    bundle = Path(__file__).resolve().parents[2] / "assets/vendor/model-viewer.min.js"
    catalog = json.loads((bundle.parents[2] / "data/item-catalog.raw.json").read_text(encoding="utf-8"))
    tags = {e["id"]: e.get("asset_categories", []) for e in catalog["entries"]}
    def reload_rows():
        rows.clear(); images.clear(); models.clear(); folders.clear()
        manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
        audit_path = root / "alpha-audit.json"
        candidates = json.loads(audit_path.read_text(encoding="utf8"))["candidates"] if audit_path.is_file() else {}
        for job in manifest["results"]:
            path = (root / job["output_rel"] / "thumbnail.png").resolve()
            if not path.is_relative_to(root):
                raise ValueError("Invalid output path")
            ident = job["id"]
            folders[ident] = path.parent
            if any(r["id"] == ident for r in rows):
                raise ValueError("Duplicate job ID: " + ident)
            fingerprint = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
            if fingerprint:
                images[ident] = path
            model = (path.parent / "model.glb").resolve()
            if model.is_relative_to(root) and model.is_file():
                models[ident] = model
            report = job.get("result", {})
            from urllib.parse import quote
            rows.append(dict(id=ident, base_id=job.get('base_id',ident), representation=job.get("representation","inventory"), appearance_label=job.get("appearance_label"), name=job["display_name"], category=job.get("category",""),
                             categories=[tag for a in job.get("aliases", []) for tag in tags.get(a["id"], [])],
                             aliases=[x["id"] for x in job.get("aliases",[])], status=job.get("status",report.get("status","unknown")),
                             fingerprint=fingerprint, image="/image/"+quote(ident,safe="") if fingerprint else None,
                             model="/model/"+quote(ident,safe="") if ident in models else None,
                             model_fingerprint=hashlib.sha256(model.read_bytes()).hexdigest() if ident in models else None,
                             private_asset=bool(report.get("private_vanilla_dependencies") or str(report.get("publication","")).startswith("private")),
                             model_path=job.get("model_path",""), details=report))
            candidate = candidates.get(ident, {})
            if ident in models and candidate.get("model_fingerprint") == rows[-1]["model_fingerprint"]:
                rows[-1]["alpha_hits"] = candidate["hits"]
    reload_rows()
    def snapshot():
        result = [dict(r, model_decision=decisions.get(r["id"],{}).get("model_decision","pending") if decisions.get(r["id"],{}).get("model_fingerprint")==r["model_fingerprint"] else "pending", orientation=decisions.get(r["id"],{}).get("orientation"), decision=decisions.get(r["id"],{}).get("decision","pending") if decisions.get(r["id"],{}).get("fingerprint")==r["fingerprint"] else "pending") for r in rows]
        state_path = root / "appearance-states.json"
        states = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
        known = {r["id"]:r for r in result}
        for ident, state in states.items():
            if ident in known:
                row = known[ident]
                if row["details"].get("hidden_components") != state["hidden_components"] or row["details"].get("thumbnail_orientation") != (row.get("orientation") or state["orientation"]) or row["status"] == "failed":
                    row["decision"] = "rerender"
                continue
            base = known.get(state["base_id"])
            if base:
                result.append(dict(base,id=ident,name=base["name"]+" — "+state["label"],status="awaiting-state-render",image=None,model=None,fingerprint=None,model_fingerprint=None,decision="rerender",model_decision="pending",orientation=state["orientation"],details={"hidden_components":state["hidden_components"]}))
        entries = wiki_asset_entries(bundle.parents[2])
        pairs = set(entries)
        for row in result:
            row["on_wiki"] = (row["fingerprint"], row["model_fingerprint"]) in pairs
            d = decisions.get(row["id"], {})
            row["alpha_queued"] = bool(row.get("alpha_hits") and row["model_fingerprint"]
                                        and d.get("alpha_queue") == row["model_fingerprint"])
            row["reference_only"] = bool(d.get("reference_only"))
            row["primary"] = bool(d.get("primary")) and not row["reference_only"]
            row["group_label"] = d.get("group_label") or (row["aliases"][0] if len(row["aliases"]) == 1 else row["base_id"])
            row["custom_label"] = d.get("custom_label") or row.get("appearance_label") or row["name"]
        # Display verified catalog assets even in a fresh workspace. They are
        # read-only references, not new manifest jobs or local approvals.
        local_pairs = {(r["fingerprint"], r["model_fingerprint"]) for r in result}
        wiki_files.clear()
        for (png_hash, glb_hash), entry in entries.items():
            if (png_hash, glb_hash) in local_pairs:
                continue
            ident = "wiki:" + png_hash + ":" + glb_hash
            wiki_files[ident] = (entry["png"], entry["glb"])
            result.append(dict(
                id=ident, base_id=entry["appearance_id"], representation="wiki",
                name=entry["name"], category=entry["category"], aliases=entry["aliases"],
                status="wiki-reference", fingerprint=png_hash, model_fingerprint=glb_hash,
                image="/wiki-image/" + ident, model="/wiki-model/" + ident,
                decision="not-local", model_decision="not-local", orientation=None,
                private_asset=False, model_path="", details={"viewer_camera_orbit":entry["orbit"]},
                on_wiki=True, wiki_only=True, reference_only=False, primary=False,
                group_label=entry["aliases"][0], custom_label=entry["name"]))
        return result
    from threading import Lock
    lock = Lock()
    here = Path(__file__).resolve().parent
    default_root = here / "work/output/models" / json.loads((here.parents[1]/"research/source-lock.json").read_text())["commit"]
    settings_path = here / "work/source-settings.json"
    index_path = here / "work/vanilla-config-index.json"
    settings = json.loads(settings_path.read_text(encoding="utf-8")) if settings_path.is_file() else {}
    def valid_source(value):
        if not value: return False
        try:
            return any(p.is_dir() and p.name.casefold()=="dz" for p in Path(value).iterdir())
        except OSError:
            return False
    vanilla_source = settings.get("vanilla_source", os.environ.get("VANILLA_SOURCE", "")).strip()
    if not vanilla_source and index_path.is_file():
        vanilla_source = json.loads(index_path.read_text(encoding="utf-8")).get("source_root","")
    vanilla_available = valid_source(vanilla_source)
    if vanilla_available:
        os.environ["VANILLA_SOURCE"] = vanilla_source
    def index_info():
        if not vanilla_available: return "Choose a directory containing DZ."
        if not index_path.is_file(): return "Source valid. Build the configuration index."
        try:
            index = json.loads(index_path.read_text(encoding="utf-8"))
            if Path(index["source_root"]).resolve() != Path(vanilla_source).resolve():
                return "Source changed. Rebuild the configuration index."
            return f"Index ready: {len(index['text_configs'])} text configs, {len(index['classes'])} classes, {len(index['binary_configs'])} binary configs."
        except (OSError, ValueError, KeyError):
            return "Index invalid. Rebuild it."
    def source_status():
        return {"path":vanilla_source,"message":index_info(),"render":dict(render)}
    def save_source(value):
        nonlocal vanilla_source, vanilla_available
        value = value.strip()
        if value:
            value = str(Path(value).expanduser().resolve())
            if not valid_source(value): raise ValueError("Select the extracted project root containing DZ")
        settings_path.parent.mkdir(parents=True,exist_ok=True)
        tmp = settings_path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"vanilla_source":value},indent=2),encoding="utf-8")
        tmp.replace(settings_path)
        vanilla_source = value
        vanilla_available = valid_source(value)
        if value: os.environ["VANILLA_SOURCE"] = value
        else: os.environ.pop("VANILLA_SOURCE",None)
        render.update(vanilla_available=vanilla_available,vanilla_configured=bool(value))
        discovered_ids.clear()
    def index_worker():
        try:
            command = [sys.executable,str(here / "vanilla_config_index.py"),"--source",vanilla_source]
            with subprocess.Popen(command,cwd=here,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf-8",errors="replace") as proc:
                for line in proc.stdout:
                    with lock:
                        render["log"] = (render["log"] + line)[-24000:]
                        render["message"] = line.strip()
                code = proc.wait()
            with lock:
                render["message"] = index_info() if code == 0 else f"Index exited with code {code}"
        except Exception as e:
            with lock: render["message"] = str(e)
        finally:
            with lock: render["running"] = False
    render = {"vanilla_available": vanilla_available, "vanilla_configured": bool(vanilla_source), "running": False, "message": "Ready", "log": "", "total": 0, "completed": 0}
    queued_ids = set()
    started_ids = set()
    discovered_ids = set()
    def is_queued(row):
        return row.get("alpha_queued") or row["decision"] == "rerender" or row["model_decision"] == "rerender"

    def worker(device, missing):
        command = ["docker", "compose", "-f", "compose.yaml"]
        if device == "gpu":
            command += ["-f", "compose.gpu.yaml"]
        if vanilla_available:
            command += ["-f", "compose.vanilla.yaml"]
        command += ["run", "--rm", "assets", "render-all"]
        if vanilla_available:
            command += ["--include-vanilla"]
        if not missing:
            for ident in sorted(queued_ids):
                command += ["--select", ident]
        try:
            with subprocess.Popen(command, cwd=here, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace") as proc:
                for line in proc.stdout:
                    with lock:
                        render["log"] = (render["log"] + line)[-24000:]
                        if missing:
                            count = re.search(r"Jobs selected:\s*(\d+)", line)
                            if count: render["total"] = int(count.group(1))
                        match = re.search(r"\[(\d+)/(\d+)\]\s+(?:RENDER|RESUME SKIP|REUSE APPROVED)\s+(\S+)", line)
                        if match:
                            render["completed"] = int(match.group(1))-1 if missing else len(started_ids)
                            ident = match.group(3)
                            if missing or ident in queued_ids:
                                started_ids.add(ident)
                                render["message"] = "Processing " + ident
                            else:
                                render["message"] = "Checking batch"
                code = proc.wait()
            with lock:
                reload_rows()
                render["completed"] = render["total"] if missing and code == 0 else len(started_ids)
                remaining = sum(is_queued(r) for r in snapshot())
                render["message"] = (f"Render finished; {remaining} still queued" if remaining else "Render finished") if code == 0 else f"Render exited with code {code}"
        except Exception as e:
            with lock:
                render["message"] = str(e)
        finally:
            with lock:
                render["running"] = False
    class Handler(BaseHTTPRequestHandler):
        def respond(self, data, mime, code=200):
            self.send_response(code)
            self.send_header("Content-Type",mime)
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        def send_json(self,obj):
            self.respond(json.dumps(obj).encode(),"application/json")
        def do_GET(self):
            p=urlsplit(self.path).path
            if p=="/": self.respond(PAGE.encode(),"text/html; charset=utf-8")
            elif p=="/viewer.js" and bundle.is_file(): self.respond(bundle.read_bytes(),"text/javascript")
            elif p.startswith("/model/") and unquote(p[7:]) in models:
                self.respond(models[unquote(p[7:])].read_bytes(),"model/gltf-binary")
            elif p.startswith(("/wiki-image/", "/wiki-model/")):
                prefix, _, ident = p[1:].partition("/")
                with lock:
                    pair = wiki_files.get(unquote(ident))
                    if pair is None:
                        self.send_error(404)
                        return
                    path = pair[0 if prefix == "wiki-image" else 1]
                    assets = (bundle.parents[2] / "assets").resolve()
                    if not path.resolve().is_relative_to(assets) or not path.is_file():
                        self.send_error(404)
                        return
                    data = path.read_bytes()
                self.respond(data, "image/png" if prefix == "wiki-image" else "model/gltf-binary")
            elif p=="/render-status":
                with lock: self.send_json(dict(render))
            elif p=="/rows":
                with lock: self.send_json(snapshot())
            elif p.startswith("/image/") and unquote(p[7:]) in images:
                self.respond(images[unquote(p[7:])].read_bytes(),"image/png")
            else: self.send_error(404)
        def do_POST(self):
            if self.path not in ("/decisions", "/render", "/open-folder", "/stage", "/state", "/discover", "/sources"): self.send_error(404);return
            if self.headers.get("Origin") != f"http://127.0.0.1:{self.server.server_port}" or self.headers.get("Content-Type")!="application/json":
                self.send_error(403);return
            try:
                size=int(self.headers.get("Content-Length","0"))
                if not 0<size<=1000000: raise ValueError("Invalid payload size")
                changes=json.loads(self.rfile.read(size))
                with lock:
                    if isinstance(changes, dict) and str(changes.get("id", "")).startswith("wiki:"):
                        raise ValueError("Wiki reference is read-only")
                    if isinstance(changes, list) and any(str(c.get("id", "")).startswith("wiki:") for c in changes):
                        raise ValueError("Wiki reference is read-only")
                    if self.path == "/open-folder":
                        folder = folders[changes["id"]].resolve()
                        if not folder.is_relative_to(root) or not folder.is_dir():
                            raise ValueError("Output folder unavailable")
                        if sys.platform == "win32":
                            os.startfile(str(folder))
                        else:
                            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(folder)])
                        self.send_json({"ok": True})
                        return
                    if render["running"]: raise ValueError("Render already running; review is locked")
                    if self.path == "/state":
                        if root != default_root.resolve(): raise ValueError("States require the default batch")
                        r = next(x for x in rows if x["id"] == changes["id"])
                        label = changes["label"].strip()
                        hidden = changes["hidden_components"]
                        orientation = changes["orientation"]
                        if not label or len(label)>60 or not isinstance(hidden,list) or not hidden or not set(hidden).issubset(r["details"].get("geometry_selections", {})):
                            raise ValueError("Invalid state selection or name")
                        if not r["details"].get("geometry_partitions"): raise ValueError("Rerender base model first")
                        if not all(isinstance(orientation.get(k),(int,float)) and math.isfinite(orientation[k]) for k in ("theta","phi","roll")) or not 0.1 <= orientation["phi"] <= 179.9 or abs(orientation["roll"]) > 180:
                            raise ValueError("Invalid orientation")
                        slug = re.sub(r"[^a-z0-9]+","-",label.lower()).strip("-")
                        if not slug: raise ValueError("Use a name with letters or numbers")
                        ident = r["id"] + "--state-" + slug
                        state_path = root / "appearance-states.json"
                        states = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
                        if ident in states and changes.get("replace") is not True: raise ValueError("State already exists; choose another name or confirm replacing it")
                        states[ident] = dict(base_id=r["id"],label=label,hidden_components=sorted(set(hidden)),orientation=orientation)
                        tmp = state_path.with_suffix(".tmp")
                        tmp.write_text(json.dumps(states,indent=2)+"\n",encoding="utf-8")
                        tmp.replace(state_path)
                        self.send_json({"id":ident})
                        return
                    if self.path == "/stage":
                        if root != default_root.resolve(): raise ValueError("Staging requires the default batch")
                        from stage_batch import stage
                        self.send_json(stage(root))
                        return
                    if self.path == "/sources":
                        action = changes.get("action")
                        if action == "status":
                            self.send_json(source_status())
                        elif action == "browse":
                            try:
                                import tkinter as tk
                                from tkinter import filedialog
                                window = tk.Tk()
                                window.withdraw()
                                window.attributes("-topmost",True)
                                try: chosen = filedialog.askdirectory(initialdir=vanilla_source or str(Path.home()),parent=window)
                                finally: window.destroy()
                            except Exception as exc:
                                raise ValueError("Folder picker unavailable; type the directory path instead: "+str(exc))
                            self.send_json({"chosen":chosen})
                        elif action in ("save","index"):
                            save_source(changes["path"])
                            if action == "index":
                                if not vanilla_available: raise ValueError("Select a source before indexing")
                                render.update(running=True,message="Building local configuration index…",log="",total=0,completed=0)
                                threading.Thread(target=index_worker,daemon=True).start()
                            self.send_json(source_status())
                        else: raise ValueError("Unknown source action")
                        return
                    if self.path == "/discover":
                        if root != default_root.resolve(): raise ValueError("Discovery requires the default batch")
                        if not vanilla_available: raise ValueError("Configure VANILLA_SOURCE first")
                        index_path = here / "work/vanilla-config-index.json"
                        if not index_path.is_file(): raise ValueError("Run vanilla_config_index.py first")
                        index = json.loads(index_path.read_text(encoding="utf-8"))
                        if Path(index["source_root"]).resolve() != Path(vanilla_source).resolve():
                            raise ValueError("Configuration index belongs to another source; rebuild it")
                        os.environ["VANILLA_ROOT"] = vanilla_source
                        os.environ["VANILLA_CONFIG_INDEX"] = str(index_path)
                        from render_all import discover_jobs, missing_dependencies, safe_slug, verified_pair
                        jobs, _, stats = discover_jobs(root.name, here / "work/upstream", here.parents[1], include_vanilla=True)
                        candidates = []
                        known = {r["id"]:r for r in snapshot()}
                        for job in jobs:
                            ident = job["id"]
                            row = known.get(ident,{})
                            if row.get("reference_only") or not job.get("aliases"): continue
                            folder = root / job["kind"] / safe_slug(ident)
                            complete = all((folder / f).is_file() for f in ("thumbnail.png","model.glb","render-report.json"))
                            if complete and row.get("status") in ("rendered","needs-review","reused-approved"): continue
                            published = bool(verified_pair(job, here.parents[1]))
                            candidates.append(dict(id=ident,name=job["display_name"],category=job.get("category",""),
                                published=published, categories=job.get("categories", []),
                                aliases=[a["id"] for a in job["aliases"]] + job.get("selectors", []),
                                model=job["model_path"],source="vanilla" if job["model_path"].lower().startswith("dz/") else "custom",status=row.get("status","missing"),representation=job.get("representation","inventory"),group=job.get("aliases",[{}])[0].get("id",ident)))
                        discovered_ids.clear()
                        discovered_ids.update(j["id"] for j in candidates)
                        self.send_json({
                            "jobs": [j for j in candidates if not j["published"]],
                            "verified": [j for j in candidates if j["published"]],
                            "unresolved": stats["unresolved_model_classes"] + missing_dependencies(jobs),
                        })
                        return
                    if self.path == "/render":
                        if root != default_root.resolve(): raise ValueError("Rendering is supported only for the default batch")
                        if vanilla_source and not vanilla_available: raise ValueError("VANILLA_SOURCE points to an unavailable directory; restart reviewer with a valid source")
                        device = changes.get("device")
                        if device not in ("cpu", "gpu"): raise ValueError("Invalid render device")
                        missing = changes.get("missing") is True
                        if missing and not vanilla_available: raise ValueError("Configure VANILLA_SOURCE before discovering missing vanilla models")
                        selected = changes.get("selected")
                        if missing: raise ValueError("Discover and select missing models first")
                        if selected is not None:
                            if not isinstance(selected,list) or not selected or not all(isinstance(i,str) and i in discovered_ids for i in selected): raise ValueError("Invalid selection; discover again")
                        elif not any(is_queued(r) for r in snapshot()): raise ValueError("No queued items")
                        queued_ids.clear(); started_ids.clear()
                        queued_ids.update(r["id"] for r in snapshot() if is_queued(r))
                        if selected is not None:
                            queued_ids.clear(); queued_ids.update(selected)
                        render.update(running=True, message="Starting renderer...", log="", total=0 if missing else len(queued_ids), completed=0)
                        threading.Thread(target=worker, args=(device, missing), daemon=True).start()
                        self.send_json(dict(render))
                        return
                    updated=dict(decisions)
                    for c in changes:
                        r=next(x for x in rows if x["id"]==c["id"])
                        if "alpha_queue" in c:
                            if (type(c["alpha_queue"]) is not bool or not r.get("alpha_hits")
                                    or c["model_fingerprint"] != r["model_fingerprint"]
                                    or hashlib.sha256(models[r["id"]].read_bytes()).hexdigest() != r["model_fingerprint"]):
                                raise ValueError("Invalid or stale alpha candidate")
                            entry = dict(updated.get(r["id"], {}))
                            if c["alpha_queue"]:
                                entry["alpha_queue"] = r["model_fingerprint"]
                            else:
                                entry.pop("alpha_queue", None)
                            updated[r["id"]] = entry
                            continue
                        if "reference_only" in c or "primary" in c or "group_label" in c or "custom_label" in c:
                            entry = dict(updated.get(r["id"], {}))
                            for field in ("group_label","custom_label"):
                                if field in c:
                                    if not isinstance(c[field],str) or len(c[field])>120: raise ValueError("Invalid appearance label")
                                    entry[field] = c[field].strip()
                            if "reference_only" in c:
                                if type(c["reference_only"]) is not bool: raise ValueError("Invalid reference flag")
                                entry["reference_only"] = c["reference_only"]
                                if entry["reference_only"]:
                                    entry["primary"] = False
                            if c.get("primary") is True:
                                if entry.get("reference_only"): raise ValueError("Reference-only appearance cannot be primary")
                                for sibling in rows:
                                    if sibling["base_id"] == r["base_id"] or (len(r["aliases"]) == 1 and sibling["aliases"] == r["aliases"]):
                                        updated[sibling["id"]] = {**updated.get(sibling["id"], {}), "primary": False}
                                entry["primary"] = True
                            updated[r["id"]] = entry
                            continue
                        if updated.get(r["id"], {}).get("reference_only") and (c.get("decision") == "approved" or c.get("model_decision") == "approved"):
                            raise ValueError("Restore release eligibility before approving")
                        if "model_decision" in c:
                            if not r["model"] or c["model_fingerprint"] != r["model_fingerprint"] or c["model_decision"] not in ("approved","reject","rerender","pending") or hashlib.sha256(models[r["id"]].read_bytes()).hexdigest()!=r["model_fingerprint"]:
                                raise ValueError("Invalid or stale model decision")
                            updated[r["id"]]={**updated.get(r["id"],{}), "model_decision":c["model_decision"], "model_fingerprint":c["model_fingerprint"]}
                            continue
                        if c["fingerprint"]!=r["fingerprint"] or c["decision"] not in ("approved","reject","rerender","pending"):
                            raise ValueError("Invalid or stale decision")
                        if c["decision"]=="approved" and not r["image"]: raise ValueError("Missing thumbnail")
                        if r["image"] and hashlib.sha256(images[r["id"]].read_bytes()).hexdigest()!=r["fingerprint"]:
                            raise ValueError("Thumbnail changed; restart review")
                        entry={**updated.get(r["id"],{}), **{k:c[k] for k in ("decision","fingerprint")}}
                        orientation=c.get("orientation",updated.get(r["id"],{}).get("orientation"))
                        if orientation is not None:
                            if not all(isinstance(orientation.get(k),(int,float)) and math.isfinite(orientation[k]) for k in ("theta","phi","roll")) or not 0.1 <= orientation["phi"] <= 179.9 or abs(orientation["roll"]) > 180:
                                raise ValueError("Invalid camera orientation")
                            entry["orientation"]=orientation
                        updated[r["id"]]=entry
                    tmp=store.with_suffix(".tmp")
                    tmp.write_text(json.dumps(updated,indent=2)+"\n",encoding="utf-8")
                    tmp.replace(store)
                    decisions.clear();decisions.update(updated)
                    self.send_json(snapshot())
            except (ValueError,KeyError,TypeError,StopIteration,OSError) as e:
                self.respond(str(e).encode(),"text/plain",400)
    server=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    url=f"http://127.0.0.1:{server.server_port}"
    print("Review:",url,"| decisions:",store,flush=True)
    webbrowser.open(url)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=8766)
    p.add_argument("--root",type=Path)
    a=p.parse_args()
    here=Path(__file__).resolve().parent
    revision=json.loads((here.parents[1]/"research/source-lock.json").read_text())["commit"]
    root = a.root or here/"work/output/models"/revision
    if a.root is None:
        ensure_default_manifest(root, revision)
    serve(root,a.port)
