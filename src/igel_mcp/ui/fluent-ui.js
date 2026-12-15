/*! Fluent UI Web Components 3.2.5 and @fluentui/tokens 1.0.0-alpha.25, (c) Microsoft Corporation, MIT License, https://github.com/microsoft/fluentui - bundled with esbuild for the igel-mcp setup wizard (button, text-input, checkbox, switch, radio, radio-group, field, dialog, dialog-body) */
(()=>{var Nn=t=>{throw TypeError(t)};var So=(t,e,r)=>e.has(t)||Nn("Cannot "+r);var h=(t,e,r)=>(So(t,e,"read from private field"),r?r.call(t):e.get(t)),q=(t,e,r)=>e.has(t)?Nn("Cannot add the same private member more than once"):e instanceof WeakSet?e.add(t):e.set(t,r),L=(t,e,r,o)=>(So(t,e,"write to private field"),o?o.call(t,r):e.set(t,r),r),E=(t,e,r)=>(So(t,e,"access private method"),r);var y=Object.freeze({prefix:"fluent",shadowRootMode:"open",registry:globalThis.customElements});var Wt={submit:"submit",reset:"reset",button:"button"};var Pn=`${y.prefix}-button`;var Xe=class{constructor(e,r,o=!1){this.evaluate=e,this.policy=r,this.isVolatile=o}};var R;(function(t){t[t.needsArrayObservation=1101]="needsArrayObservation",t[t.onlySetDOMPolicyOnce=1201]="onlySetDOMPolicyOnce",t[t.bindingInnerHTMLRequiresTrustedTypes=1202]="bindingInnerHTMLRequiresTrustedTypes",t[t.twoWayBindingRequiresObservables=1203]="twoWayBindingRequiresObservables",t[t.hostBindingWithoutHost=1204]="hostBindingWithoutHost",t[t.unsupportedBindingBehavior=1205]="unsupportedBindingBehavior",t[t.directCallToHTMLTagNotAllowed=1206]="directCallToHTMLTagNotAllowed",t[t.onlySetTemplatePolicyOnce=1207]="onlySetTemplatePolicyOnce",t[t.cannotSetTemplatePolicyAfterCompilation=1208]="cannotSetTemplatePolicyAfterCompilation",t[t.blockedByDOMPolicy=1209]="blockedByDOMPolicy",t[t.invalidHydrationAttributeMarker=1210]="invalidHydrationAttributeMarker",t[t.duplicateRenderInstruction=1211]="duplicateRenderInstruction",t[t.missingElementDefinition=1401]="missingElementDefinition",t[t.noRegistrationForContext=1501]="noRegistrationForContext",t[t.noFactoryForResolver=1502]="noFactoryForResolver",t[t.invalidResolverStrategy=1503]="invalidResolverStrategy",t[t.cannotAutoregisterDependency=1504]="cannotAutoregisterDependency",t[t.cannotResolveKey=1505]="cannotResolveKey",t[t.cannotConstructNativeFunction=1506]="cannotConstructNativeFunction",t[t.cannotJITRegisterNonConstructor=1507]="cannotJITRegisterNonConstructor",t[t.cannotJITRegisterIntrinsic=1508]="cannotJITRegisterIntrinsic",t[t.cannotJITRegisterInterface=1509]="cannotJITRegisterInterface",t[t.invalidResolver=1510]="invalidResolver",t[t.invalidKey=1511]="invalidKey",t[t.noDefaultResolver=1512]="noDefaultResolver",t[t.cyclicDependency=1513]="cyclicDependency",t[t.connectUpdateRequiresController=1514]="connectUpdateRequiresController"})(R||(R={}));var Ne=t=>typeof t=="function",K=t=>typeof t=="string",wn=()=>{};var ul=Object.create(null),_={warn(t,e){},error(t,e){return new Error(`Error ${t}`)},addMessages(t){Object.assign(ul,t)}};var Fn=Object.freeze([]);function xt(){let t=new Map;return Object.freeze({register(e){return t.has(e.type)?!1:(t.set(e.type,e),!0)},getByType(e){return t.get(e)},getForInstance(e){if(e!=null)return t.get(e.constructor)}})}function Nr(){let t=new WeakMap;return function(e){let r=t.get(e);if(r===void 0){let o=Reflect.getPrototypeOf(e);for(;r===void 0&&o!==null;)r=t.get(o),o=Reflect.getPrototypeOf(o);r=r===void 0?[]:r.slice(0),t.set(e,r)}return r}}function re(t){t.prototype.toJSON=wn}var Pr=class extends Xe{createObserver(){return this}bind(e){return this.evaluate(e.source,e.context)}};re(Pr);function wr(t,e){return new Pr(t,e)}var yt=class{constructor(e,r){this.sub1=void 0,this.sub2=void 0,this.spillover=void 0,this.subject=e,this.sub1=r}has(e){return this.spillover===void 0?this.sub1===e||this.sub2===e:this.spillover.indexOf(e)!==-1}subscribe(e){let r=this.spillover;if(r===void 0){if(this.has(e))return;if(this.sub1===void 0){this.sub1=e;return}if(this.sub2===void 0){this.sub2=e;return}this.spillover=[this.sub1,this.sub2,e],this.sub1=void 0,this.sub2=void 0}else r.indexOf(e)===-1&&r.push(e)}unsubscribe(e){let r=this.spillover;if(r===void 0)this.sub1===e?this.sub1=void 0:this.sub2===e&&(this.sub2=void 0);else{let o=r.indexOf(e);o!==-1&&r.splice(o,1)}}notify(e){let r=this.spillover,o=this.subject;if(r===void 0){let n=this.sub1,a=this.sub2;n!==void 0&&n.handleChange(o,e),a!==void 0&&a.handleChange(o,e)}else for(let n=0,a=r.length;n<a;++n)r[n].handleChange(o,e)}},St=class{constructor(e){this.subscribers={},this.subjectSubscribers=null,this.subject=e}notify(e){var r,o;(r=this.subscribers[e])===null||r===void 0||r.notify(e),(o=this.subjectSubscribers)===null||o===void 0||o.notify(e)}subscribe(e,r){var o,n;let a;r?a=(o=this.subscribers[r])!==null&&o!==void 0?o:this.subscribers[r]=new yt(this.subject):a=(n=this.subjectSubscribers)!==null&&n!==void 0?n:this.subjectSubscribers=new yt(this.subject),a.subscribe(e)}unsubscribe(e,r){var o,n;r?(o=this.subscribers[r])===null||o===void 0||o.unsubscribe(e):(n=this.subjectSubscribers)===null||n===void 0||n.unsubscribe(e)}};var Pe=[],Bo=[],pl=globalThis.requestAnimationFrame,Po=!0;function hl(){if(Bo.length)throw Bo.shift()}function gl(t){try{t.call()}catch(e){if(Po)Bo.push(e),setTimeout(hl,0);else throw Pe.length=0,e}}function No(){let e=0;for(;e<Pe.length;)if(gl(Pe[e]),e++,e>1024){for(let r=0,o=Pe.length-e;r<o;r++)Pe[r]=Pe[r+e];Pe.length-=e,e=0}Pe.length=0}function $n(t){Pe.push(t),Pe.length<2&&(Po?pl(No):No())}var V=Object.freeze({enqueue:$n,next:()=>new Promise($n),process:No,setMode:t=>Po=t});var Ue=Object.freeze({unknown:void 0,coupled:1}),k=(()=>{let t=V.enqueue,e=/(:|&&|\|\||if|\?\.)/,r=new WeakMap,o,n=u=>{throw _.error(R.needsArrayObservation)};function a(u){var c;let f=(c=u.$fastController)!==null&&c!==void 0?c:r.get(u);return f===void 0&&(Array.isArray(u)?f=n(u):r.set(u,f=new St(u))),f}let i=Nr();class l{constructor(c){this.name=c,this.field=`_${c}`,this.callback=`${c}Changed`}getValue(c){return o!==void 0&&o.watch(c,this.name),c[this.field]}setValue(c,f){let x=this.field,N=c[x];if(N!==f){c[x]=f;let A=c[this.callback];Ne(A)&&A.call(c,N,f),a(c).notify(this.name)}}}class d extends yt{constructor(c,f,x=!1){super(c,f),this.expression=c,this.isVolatileBinding=x,this.needsRefresh=!0,this.needsQueue=!0,this.isAsync=!0,this.first=this,this.last=null,this.propertySource=void 0,this.propertyName=void 0,this.notifier=void 0,this.next=void 0}setMode(c){this.isAsync=this.needsQueue=c}bind(c){let f=this.observe(c.source,c.context);return!c.isBound&&this.requiresUnbind(c)&&c.onUnbind(this),f}requiresUnbind(c){return c.sourceLifetime!==Ue.coupled||this.first!==this.last||this.first.propertySource!==c.source}unbind(c){this.dispose()}observe(c,f){this.needsRefresh&&this.last!==null&&this.dispose();let x=o;o=this.needsRefresh?this:void 0,this.needsRefresh=this.isVolatileBinding;let N;try{N=this.expression(c,f)}finally{o=x}return N}disconnect(){this.dispose()}dispose(){if(this.last!==null){let c=this.first;for(;c!==void 0;)c.notifier.unsubscribe(this,c.propertyName),c=c.next;this.last=null,this.needsRefresh=this.needsQueue=this.isAsync}}watch(c,f){let x=this.last,N=a(c),A=x===null?this.first:{};if(A.propertySource=c,A.propertyName=f,A.notifier=N,N.subscribe(this,f),x!==null){if(!this.needsRefresh){let te;o=void 0,te=x.propertySource[x.propertyName],o=this,c===te&&(this.needsRefresh=!0)}x.next=A}this.last=A}handleChange(){this.needsQueue?(this.needsQueue=!1,t(this)):this.isAsync||this.call()}call(){this.last!==null&&(this.needsQueue=this.isAsync,this.notify(this))}*records(){let c=this.first;for(;c!==void 0;)yield c,c=c.next}}return re(d),Object.freeze({setArrayObserverFactory(u){n=u},getNotifier:a,track(u,c){o&&o.watch(u,c)},trackVolatile(){o&&(o.needsRefresh=!0)},notify(u,c){a(u).notify(c)},defineProperty(u,c){K(c)&&(c=new l(c)),i(u).push(c),Reflect.defineProperty(u,c.name,{enumerable:!0,get(){return c.getValue(this)},set(f){c.setValue(this,f)}})},getAccessors:i,binding(u,c,f=this.isVolatileBinding(u)){return new d(u,c,f)},isVolatileBinding(u){return e.test(u.toString())}})})();function I(t,e){k.defineProperty(t,e)}var Tn=(()=>{let t=null;return{get(){return t},set(e){t=e}}})(),He=Object.freeze({default:{index:0,length:0,get event(){return He.getEvent()},eventDetail(){return this.event.detail},eventTarget(){return this.event.target}},getEvent(){return Tn.get()},setEvent(t){Tn.set(t)}});var wo=class extends Xe{createObserver(e){return k.binding(this.evaluate,e,this.isVolatile)}};function Fr(t,e,r=k.isVolatileBinding(t)){return new wo(t,e,r)}var $=Object.freeze({none:0,attribute:1,booleanAttribute:2,property:3,content:4,tokenList:5,event:6});var fl=/^[\u0000-\u0020\u007F]+|[\u0000-\u0020\u007F]+$/g,ml=/[\u0000-\u0020\u007F]+/g,bl=/^(?:javascript|vbscript|data):/;function Fo(t){return t.replace(fl,"")}function vl(t){try{return decodeURIComponent(t)}catch{return t}}function kl(t){let e=Fo(t);for(let r=0;r<3;++r){let o=vl(e);if(o===e)break;e=Fo(o)}return e=e.replace(ml,"").toLowerCase(),bl.test(e)}function xl(t){let e=Fo(t);return kl(e)?"":e}function Ie(t,e,r,o){return(n,a,i,...l)=>{i!=null&&(i=xl(`${i}`)),o(n,a,i,...l)}}function p(t,e,r,o){throw _.error(R.blockedByDOMPolicy,{aspectName:r,tagName:t??"text"})}var yl={"a.href":Ie,"area.href":Ie,"embed.src":p,"form.action":Ie,"frame.src":Ie,"iframe.src":Ie,"iframe.srcdoc":p,"link.href":p,"object.data":p,"script.src":p,"script.text":p},Sl={"button.formaction":Ie,"input.formaction":Ie,"object.codebase":p},Bl={"button.formAction":Ie,"input.formAction":Ie,"object.codeBase":p,"script.innerText":p,"script.textContent":p,"style.innerText":p,"style.textContent":p};function Nl(t,e,r){var o;let n=e===$.attribute?Sl:e===$.property?Bl:void 0;if(n){let a=`${t}.${r}`;return(o=n[a])!==null&&o!==void 0?o:yl[a]}}var Pl={onabort:p,onauxclick:p,onbeforeinput:p,onbeforematch:p,onblur:p,oncancel:p,oncanplay:p,oncanplaythrough:p,onchange:p,onclick:p,onclose:p,oncontextlost:p,oncontextmenu:p,oncontextrestored:p,oncopy:p,oncuechange:p,oncut:p,ondblclick:p,ondrag:p,ondragend:p,ondragenter:p,ondragleave:p,ondragover:p,ondragstart:p,ondrop:p,ondurationchange:p,onemptied:p,onended:p,onerror:p,onfocus:p,onformdata:p,oninput:p,oninvalid:p,onkeydown:p,onkeypress:p,onkeyup:p,onload:p,onloadeddata:p,onloadedmetadata:p,onloadstart:p,onmousedown:p,onmouseenter:p,onmouseleave:p,onmousemove:p,onmouseout:p,onmouseover:p,onmouseup:p,onpaste:p,onpause:p,onplay:p,onplaying:p,onprogress:p,onratechange:p,onreset:p,onresize:p,onscroll:p,onsecuritypolicyviolation:p,onseeked:p,onseeking:p,onselect:p,onslotchange:p,onstalled:p,onsubmit:p,onsuspend:p,ontimeupdate:p,ontoggle:p,onvolumechange:p,onwaiting:p,onwebkitanimationend:p,onwebkitanimationiteration:p,onwebkitanimationstart:p,onwebkittransitionend:p,onwheel:p};function wl(t,e){if(t===$.property&&e==="innerHTML")return p;if(t===$.attribute||t===$.property||t===$.event)return Pl[e]}function An(t,e,r,o){var n;let a=(n=Nl((t??"").toLowerCase(),e,r))!==null&&n!==void 0?n:wl(e,r);return a?a(t,e,r,o):o}var Cn=t=>t,Fl=globalThis.trustedTypes?globalThis.trustedTypes.createPolicy("fast-html",{createHTML:Cn}):{createHTML:Cn},Hn=Object.freeze({createHTML(t){return Fl.createHTML(t)},protect:An}),$o=Hn,Oe=Object.freeze({get policy(){return $o},setPolicy(t){if($o!==Hn)throw _.error(R.onlySetDOMPolicyOnce);$o=t},setAttribute(t,e,r){r==null?t.removeAttribute(e):t.setAttribute(e,r)},setBooleanAttribute(t,e,r){r?t.setAttribute(e,""):t.removeAttribute(e)}});var To="boolean",In="reflect",Bt=Object.freeze({locate:Nr()}),Ln={toView(t){return t?"":null},fromView(t){return!!t}};function On(t){if(t==null)return null;let e=t*1;return isNaN(e)?null:e}var Xt={toView(t){let e=On(t);return e&&e.toString()},fromView:On},Gt=class t{constructor(e,r,o=r.toLowerCase(),n=In,a){this.guards=new Set,this.Owner=e,this.name=r,this.attribute=o,this.mode=n,this.converter=a,this.fieldName=`_${r}`,this.callbackName=`${r}Changed`,this.hasCallback=this.callbackName in e.prototype,n===To&&a===void 0&&(this.converter=Ln)}setValue(e,r){let o=e[this.fieldName],n=this.converter;n!==void 0&&(r=n.fromView(r)),o!==r&&(e[this.fieldName]=r,this.tryReflectToAttribute(e),this.hasCallback&&e[this.callbackName](o,r),e.$fastController.notify(this.name))}getValue(e){return k.track(e,this.name),e[this.fieldName]}onAttributeChangedCallback(e,r){this.guards.has(e)||(this.guards.add(e),this.mode===To?this.setValue(e,r!==null):this.setValue(e,r),this.guards.delete(e))}tryReflectToAttribute(e){let r=this.mode,o=this.guards;o.has(e)||r==="fromView"||V.enqueue(()=>{o.add(e);let n=e[this.fieldName];switch(r){case In:{let a=this.converter;Oe.setAttribute(e,this.attribute,a!==void 0?a.toView(n):n);break}case To:Oe.setBooleanAttribute(e,this.attribute,n);break}o.delete(e)})}static collect(e,...r){let o=[];r.push(Bt.locate(e));for(let n=0,a=r.length;n<a;++n){let i=r[n];if(i!==void 0)for(let l=0,d=i.length;l<d;++l){let u=i[l];K(u)?o.push(new t(e,u)):o.push(new t(e,u.property,u.attribute,u.mode,u.converter))}}return o}};function m(t,e){let r;function o(n,a){arguments.length>1&&(r.property=a),Bt.locate(n.constructor).push(r)}if(arguments.length>1){r={},o(t,e);return}return r=t===void 0?{}:t,o}var Ao;function Rn(t){return t.reduce((e,r)=>(r instanceof oe?e.push(...Rn(r.styles)):e.push(r),e),[])}var oe=class t{get strategy(){return this._strategy===null&&(Ao||t.setDefaultStrategy(t.supportsAdoptedStyleSheets?$l():Al()),this.withStrategy(Ao)),this._strategy}constructor(e){this.styles=e,this.targets=new WeakSet,this._strategy=null}addStylesTo(e){this.strategy.addStylesTo(e),this.targets.add(e)}removeStylesFrom(e){this.strategy.removeStylesFrom(e),this.targets.delete(e)}isAttachedTo(e){return this.targets.has(e)}withStrategy(e){return this._strategy=new e(Rn(this.styles)),this}static setDefaultStrategy(e){Ao=e}static normalize(e){return e===void 0?void 0:Array.isArray(e)?new t(e):e instanceof t?e:new t([e])}};oe.supportsAdoptedStyleSheets=Array.isArray(document.adoptedStyleSheets)&&"replace"in CSSStyleSheet.prototype;function $l(){let t=new Map;return class{constructor(r){this.sheets=r.map(o=>{if(o instanceof CSSStyleSheet)return o;let n=t.get(o);return n===void 0&&(n=new CSSStyleSheet,n.replaceSync(o),t.set(o,n)),n})}addStylesTo(r){let o=r;o.adoptedStyleSheets=[...o.adoptedStyleSheets,...this.sheets]}removeStylesFrom(r){let o=r;o.adoptedStyleSheets=o.adoptedStyleSheets.filter(n=>this.sheets.indexOf(n)===-1)}}}var Tl=0;function Al(){return class{constructor(e){this.styles=e,this.styleClass=`fast-${++Tl}`}addStylesTo(e){let r=e===document?document.body:e;for(let o=0;o<this.styles.length;o++){let n=document.createElement("style");n.innerHTML=this.styles[o],n.className=this.styleClass,r.append(n)}}removeStylesFrom(e){let r=e===document?document.body:e,o=r.querySelectorAll(`.${this.styleClass}`);for(let n=0,a=o.length;n<a;++n)r.removeChild(o[n])}}}var Co={define(t,e,r,o,n){o.define(t,e,r)}};var Cl={},Dn=new WeakMap,Ho=xt(),$r=new WeakMap,En=new WeakMap,Nt=Object.freeze({register(t){if(!Ho.register(t))return!1;let e=_n(t.registry);return Object.prototype.hasOwnProperty.call(e,t.name)||k.defineProperty(e,t.name),e[t.name]=t.type,!0},getByType:Ho.getByType,getForInstance:Ho.getForInstance,whenRegistered:Hl});function _n(t=customElements){if(t===customElements)return Cl;let e=Dn.get(t);return e||(e={},Dn.set(t,e)),e}function Mn(t){return t===void 0?void 0:Nt.getByType(t)}function Hl(t,e=customElements){let r=_n(e);Object.prototype.hasOwnProperty.call(r,t)||k.defineProperty(r,t);let o=Mn(r[t]);return o!==void 0?Promise.resolve(o):new Promise(n=>{let a=k.getNotifier(r),i={handleChange:()=>{let l=Mn(r[t]);l!==void 0&&(a.unsubscribe(i,t),n(l))}};a.subscribe(i,t)})}function zn(t,e){if(En.has(e))return!1;let r=$r.get(t),o=r===void 0;r===void 0&&(r=new Set,$r.set(t,r));let n=new WeakRef(e);return r.add(n),En.set(e,n),o}function Vn(t,e){let r=$r.get(t);if(r!==void 0){$r.delete(t);for(let o of r){let n=o.deref();n!==void 0&&e(n)}}}var jn={mode:"open"},Wn={},Gn=new Set,Ar=new WeakMap,Tr=new WeakMap,rt=new WeakMap,Xn=new WeakMap,Il=new WeakMap;function Ol(t){return Ne(t)}function Ll(t){return typeof t?.then=="function"}function Un(t,e){if(Tr.delete(t),t.template===void 0&&e!==void 0&&(t.template=e),t.template!==void 0)return rt.delete(t),Ar.delete(t),t.template}function Io(t,e=t.registry,r){if(!r?.length)return;let o=t,n=Xn.get(o);if(!n?.has(e)){n===void 0&&(n=new WeakSet,Xn.set(o,n)),n.add(e);for(let a of r)a(t)}}function Cr(t){var e;return(e=Il.get(t))!==null&&e!==void 0?e:null}function Oo(t){if(t.template!==void 0)return rt.delete(t),t.template;let e=Tr.get(t);if(e)return e;let r=Ar.get(t);if(!r)return;rt.delete(t);let o;try{o=r(t)}catch(n){throw rt.set(t,n),n}if(Ll(o)){let n=Promise.resolve(o).then(a=>Un(t,a)).catch(a=>{throw Tr.delete(t),rt.set(t,a),a});return Tr.set(t,n),n}return Un(t,o)}function Rl(t,e){let r=t;if(e===void 0){rt.delete(r);return}rt.set(r,e)}var me=class t{get isDefined(){return this.platformDefined}constructor(e,r=e.definition){var o;this.platformDefined=!1,K(r)&&(r={name:r}),this.type=e,this.name=r.name,this.registry=(o=r.registry)!==null&&o!==void 0?o:customElements,Ol(r.template)?Ar.set(this,r.template):this.template=r.template;let n=e.prototype,a=Gt.collect(e,r.attributes),i=new Array(a.length),l={},d={};for(let u=0,c=a.length;u<c;++u){let f=a[u];i[u]=f.attribute,l[f.name]=f,d[f.attribute]=f,k.defineProperty(n,f)}Reflect.defineProperty(e,"observedAttributes",{value:i,enumerable:!0}),this.attributes=a,this.propertyLookup=l,this.attributeLookup=d,this.shadowOptions=r.shadowOptions===void 0?jn:r.shadowOptions===null?void 0:Object.assign(Object.assign({},jn),r.shadowOptions),this.elementOptions=r.elementOptions===void 0?Wn:Object.assign(Object.assign({},Wn),r.elementOptions),this.styles=oe.normalize(r.styles),this.schema=r.schema,Nt.register(this)}define(e=this.registry,r){let o=this.type;if(!e.get(this.name)){if(Io(this,e,r),this.template===void 0&&Ar.has(this))return Promise.resolve().then(()=>Oo(this)).then(a=>{if(a!==void 0&&!e.get(this.name)){let i=this.platformDefined;this.platformDefined=!0,Co.define(this.name,o,this.elementOptions,e,i)}}).catch(a=>{Rl(this,a),k.notify(this,"template")}),this;let n=this.platformDefined;this.platformDefined=!0,Co.define(this.name,o,this.elementOptions,e,n)}return this}static compose(e,r){let o=Gn.has(e)||Nt.getByType(e)?new t(class extends e{},r):new t(e,r);return Promise.resolve(o)}static registerBaseType(e){Gn.add(e)}};me.getByType=Nt.getByType;me.getForInstance=Nt.getForInstance;k.defineProperty(me.prototype,"template");var Dl={bubbles:!0,composed:!0,cancelable:!0},Lo="isConnected",Yn=new WeakMap,Ro=Symbol("fast-late-attribute-observer");function Hr(t){var e,r;return(r=(e=t.shadowRoot)!==null&&e!==void 0?e:Yn.get(t))!==null&&r!==void 0?r:null}var qn,ne;(function(t){t[t.connecting=0]="connecting",t[t.connected=1]="connected",t[t.disconnecting=2]="disconnecting",t[t.disconnected=3]="disconnected"})(ne||(ne={}));var qe=class t{get isConnected(){return k.track(this,Lo),this.stage===ne.connected}get context(){var e,r;return(r=(e=this.view)===null||e===void 0?void 0:e.context)!==null&&r!==void 0?r:He.default}get isBound(){var e,r;return(r=(e=this.view)===null||e===void 0?void 0:e.isBound)!==null&&r!==void 0?r:!1}get sourceLifetime(){var e;return(e=this.view)===null||e===void 0?void 0:e.sourceLifetime}get template(){var e;if(this._template===null){let r=this.definition;this.source.resolveTemplate?this._template=this.source.resolveTemplate():r.template&&(this._template=(e=r.template)!==null&&e!==void 0?e:null)}return this._template}set template(e){this._template!==e&&(this._template=e,this.needsInitialization||this.renderTemplate(e))}get shadowOptions(){return this._shadowRootOptions}set shadowOptions(e){if(this._shadowRootOptions===void 0&&e!==void 0){this._shadowRootOptions=e;let r=this.source.shadowRoot;r?this.hasExistingShadowRoot=!0:(r=this.source.attachShadow(e),e.mode==="closed"&&Yn.set(this.source,r))}}get mainStyles(){var e;if(this._mainStyles===null){let r=this.definition;this.source.resolveStyles?this._mainStyles=this.source.resolveStyles():r.styles&&(this._mainStyles=(e=r.styles)!==null&&e!==void 0?e:null)}return this._mainStyles}set mainStyles(e){this._mainStyles!==e&&(this._mainStyles!==null&&this.removeStyles(this._mainStyles),this._mainStyles=e,this.needsInitialization||this.addStyles(e))}constructor(e,r){this.boundObservables=null,this.needsInitialization=!0,this.hasExistingShadowRoot=!1,this.isPrerendered=new Promise(a=>{this._resolvePrerendered=a}),this.isHydrated=new Promise(a=>{this._resolveHydrated=a}),this._template=null,this.stage=ne.disconnected,this.guardBehaviorConnection=!1,this.behaviors=null,this.behaviorsConnected=!1,this._mainStyles=null,this.$fastController=this,this.view=null,this._notifier=new St(e),this.source=e,this.definition=r,this.shadowOptions=r.shadowOptions;let o=Reflect.getPrototypeOf(e),n=o===null?[]:k.getAccessors(o);if(n.length>0){let a=this.boundObservables=Object.create(null);for(let i=0,l=n.length;i<l;++i){let d=n[i].name,u=e[d];u!==void 0&&(delete e[d],a[d]=u)}Object.keys(a).length===0&&(this.boundObservables=null)}this.captureBoundObservables()}get subject(){return this._notifier.subject}notify(e){this._notifier.notify(e)}subscribe(e,r){this._notifier.subscribe(e,r)}unsubscribe(e,r){this._notifier.unsubscribe(e,r)}onUnbind(e){var r;(r=this.view)===null||r===void 0||r.onUnbind(e)}addBehavior(e){var r,o;let n=(r=this.behaviors)!==null&&r!==void 0?r:this.behaviors=new Map,a=(o=n.get(e))!==null&&o!==void 0?o:0;a===0?(n.set(e,1),e.addedCallback&&e.addedCallback(this),e.connectedCallback&&!this.guardBehaviorConnection&&(this.stage===ne.connected||this.stage===ne.connecting)&&e.connectedCallback(this)):n.set(e,a+1)}removeBehavior(e,r=!1){let o=this.behaviors;if(o===null)return;let n=o.get(e);n!==void 0&&(n===1||r?(o.delete(e),e.disconnectedCallback&&this.stage!==ne.disconnected&&e.disconnectedCallback(this),e.removedCallback&&e.removedCallback(this)):o.set(e,n-1))}addStyles(e){var r;if(!e)return;let o=this.source;e instanceof HTMLElement?((r=Hr(o))!==null&&r!==void 0?r:this.source).append(e):e.isAttachedTo(o)||e.addStylesTo(o)}removeStyles(e){var r;if(!e)return;let o=this.source;e instanceof HTMLElement?((r=Hr(o))!==null&&r!==void 0?r:o).removeChild(e):e.isAttachedTo(o)&&e.removeStylesFrom(o)}connect(){this.stage===ne.disconnected&&(this.stage=ne.connecting,this.captureBoundObservables(),this.syncLateAttributes(),this.observeLateAttributes(),this.bindObservables(),this.connectBehaviors(),this.needsInitialization?(this.renderTemplate(this.template),this.addStyles(this.mainStyles),this.needsInitialization=!1):this.view!==null&&this.view.bind(this.source),this.stage=ne.connected,k.notify(this,Lo))}bindObservables(){if(this.boundObservables!==null){let e=this.source,r=this.boundObservables,o=Object.keys(r);for(let n=0,a=o.length;n<a;++n){let i=o[n];e[i]=r[i]}this.boundObservables=null}}captureBoundObservables(){let e=this.source,r=Object.getOwnPropertyNames(e),o=a=>{let i=Reflect.getPrototypeOf(e);for(;i!==null;){let l=Reflect.getOwnPropertyDescriptor(i,a);if(l?.get||l?.set)return!0;i=Reflect.getPrototypeOf(i)}return!1},n=this.boundObservables;for(let a=0,i=r.length;a<i;++a){let d=r[a];if(!o(d))continue;let u=e[d];if(u===void 0){delete e[d];continue}delete e[d],(n??(n=this.boundObservables=Object.create(null)))[d]=u}}syncLateAttributes(){let e=Cr(this.definition);if(e!==null)for(let r of Object.keys(e))this.source.hasAttribute(r)&&this.onAttributeChangedCallback(r,null,this.source.getAttribute(r))}observeLateAttributes(){let e=Cr(this.definition);if(e===null)return;let r=this.source;r[Ro]===void 0&&(r[Ro]=new MutationObserver(o=>{let n=r.$fastController,a=Cr(n.definition);if(a!==null)for(let i=0,l=o.length;i<l;++i){let d=o[i].attributeName;d===null||a[d]===void 0||n.onAttributeChangedCallback(d,null,r.getAttribute(d))}}),r[Ro].observe(r,{attributes:!0,attributeFilter:Object.keys(e)}))}connectBehaviors(){if(this.behaviorsConnected===!1){let e=this.behaviors;if(e!==null){this.guardBehaviorConnection=!0;for(let r of e.keys())r.connectedCallback&&r.connectedCallback(this);this.guardBehaviorConnection=!1}this.behaviorsConnected=!0}}disconnectBehaviors(){if(this.behaviorsConnected===!0){let e=this.behaviors;if(e!==null)for(let r of e.keys())r.disconnectedCallback&&r.disconnectedCallback(this);this.behaviorsConnected=!1}}disconnect(){this.stage===ne.connected&&(this.stage=ne.disconnecting,k.notify(this,Lo),this.view!==null&&this.view.unbind(),this.disconnectBehaviors(),this.stage=ne.disconnected)}onAttributeChangedCallback(e,r,o){let n=this.definition.attributeLookup[e];n!==void 0&&n.onAttributeChangedCallback(this.source,o)}emit(e,r,o){return this.stage===ne.connected?this.source.dispatchEvent(new CustomEvent(e,Object.assign(Object.assign({detail:r},Dl),o))):!1}renderTemplate(e){var r;let o=this.source,n=(r=Hr(o))!==null&&r!==void 0?r:o;if(this.view!==null)this.view.dispose(),this.view=null;else if((!this.needsInitialization||this.hasExistingShadowRoot)&&(!this.hasExistingShadowRoot||!this.needsInitialization))for(let a=n.firstChild;a!==null;a=n.firstChild)n.removeChild(a);if(e){let a=this.hasExistingShadowRoot&&this.needsInitialization,i=!1;a&&t.hydrationHook&&(i=t.hydrationHook(this,e,o,n)),i||this.renderClientSide(e,o,n),this._resolvePrerendered(a),this._resolveHydrated(i)}else this.needsInitialization&&(this._resolvePrerendered(!1),this._resolveHydrated(!1))}renderClientSide(e,r,o){if(this.hasExistingShadowRoot){for(let n=o.firstChild;n!==null;n=o.firstChild)o.removeChild(n);this.hasExistingShadowRoot=!1}this.view=e.render(r,o,r),this.view.sourceLifetime=Ue.coupled}static forCustomElement(e,r=!1){let o=e.$fastController;if(o!==void 0&&!r)return o;let n=me.getForInstance(e);if(n===void 0)throw _.error(R.missingElementDefinition);if(n.template===void 0&&zn(n,e)){let a=k.getNotifier(n),i={handleChange:()=>{a.unsubscribe(i,"template"),Vn(n,l=>{let d=l;t.forCustomElement(d,!0),d.isConnected&&d.$fastController.connect()})}};a.subscribe(i,"template")}return e.$fastController=new qn(e,n)}static setStrategy(e){qn=e}static installHydrationHook(e){t.hydrationHook=e}};qe.hydrationHook=null;re(qe);qe.setStrategy(qe);function Ir(t){var e;return"adoptedStyleSheets"in t?t:(e=Hr(t))!==null&&e!==void 0?e:t.getRootNode()}var Or=class t{constructor(e){let r=t.styleSheetCache;this.sheets=e.map(o=>{if(o instanceof CSSStyleSheet)return o;let n=r.get(o);return n===void 0&&(n=new CSSStyleSheet,n.replaceSync(o),r.set(o,n)),n})}addStylesTo(e){Jn(Ir(e),this.sheets)}removeStylesFrom(e){Qn(Ir(e),this.sheets)}};Or.styleSheetCache=new Map;var El=0,Ml=()=>`fast-${++El}`;function Kn(t){return t===document?document.body:t}var Do=class{constructor(e){this.styles=e,this.styleClass=Ml()}addStylesTo(e){e=Kn(Ir(e));let r=this.styles,o=this.styleClass;for(let n=0;n<r.length;n++){let a=document.createElement("style");a.innerHTML=r[n],a.className=o,e.append(a)}}removeStylesFrom(e){e=Kn(Ir(e));let r=e.querySelectorAll(`.${this.styleClass}`);for(let o=0,n=r.length;o<n;++o)e.removeChild(r[o])}},Jn=(t,e)=>{t.adoptedStyleSheets=[...t.adoptedStyleSheets,...e]},Qn=(t,e)=>{t.adoptedStyleSheets=t.adoptedStyleSheets.filter(r=>e.indexOf(r)===-1)};if(oe.supportsAdoptedStyleSheets){try{document.adoptedStyleSheets.push(),document.adoptedStyleSheets.splice(),Jn=(t,e)=>{t.adoptedStyleSheets.push(...e)},Qn=(t,e)=>{for(let r of e){let o=t.adoptedStyleSheets.indexOf(r);o!==-1&&t.adoptedStyleSheets.splice(o,1)}}}catch{}oe.setDefaultStrategy(Or)}else oe.setDefaultStrategy(Do);function Zn(t){let e=class extends t{constructor(){super(),qe.forCustomElement(this)}$emit(r,o,n){return this.$fastController.emit(r,o,n)}connectedCallback(){this.$fastController.connect()}disconnectedCallback(){this.$fastController.disconnect()}attributeChangedCallback(r,o,n){this.$fastController.onAttributeChangedCallback(r,o,n)}};return me.registerBaseType(e),e}function _l(t){return typeof t?.then=="function"}function zl(t,e,r){return Array.isArray(e)&&(r=e,e=void 0),(Ne(t)?me.compose(t,e):me.compose(this,t)).then(n=>{Io(n,n.registry,r);let a=Oo(n);return _l(a)?a.then(()=>n.define().type):n.define().type})}function Vl(t){return Zn(t)}var Y=Object.assign(Zn(HTMLElement),{from:Vl,define:zl});function ot(t,e,r){return Object.assign({},r,{get(){return k.trackVolatile(),r.get.apply(this)}})}var Eo=xt(),Mo=Object.freeze({getForInstance:Eo.getForInstance,getByType:Eo.getByType,define(t){return Eo.register({type:t}),t}});function ea(t,e){let r=[],o="";for(let n=0,a=t.length-1;n<a;++n){o+=t[n];let i=e[n];Mo.getForInstance(i)!==void 0&&(i=i.createCSS()),i instanceof oe||i instanceof CSSStyleSheet?(o.trim()!==""&&(r.push(o),o=""),r.push(i)):o+=i}return o+=t[t.length-1],o.trim()!==""&&r.push(o),r}var D=((t,...e)=>new oe(ea(t,e))),Lr=class{constructor(e){this.value=e.length===0?"":e.length===1?e[0]:new oe(e)}createCSS(){return this.value}};Mo.define(Lr);D.partial=(t,...e)=>new Lr(ea(t,e));var _o=`fast-${Math.random().toString(36).substring(2,8)}`,Rr=`${_o}{`,Ut=`}${_o}`,jl=Ut.length,Wl=0,qt=()=>`${_o}-${++Wl}`,Dr=Object.freeze({interpolation:t=>`${Rr}${t}${Ut}`,attribute:t=>`${qt()}="${Rr}${t}${Ut}"`,comment:t=>`<!--${Rr}${t}${Ut}-->`}),Kt=Object.freeze({parse(t,e){let r=t.split(Rr);if(r.length===1)return null;let o=[];for(let n=0,a=r.length;n<a;++n){let i=r[n],l=i.indexOf(Ut),d;if(l===-1)d=i;else{let u=i.substring(0,l);o.push(e[u]),d=i.substring(l+jl)}d!==""&&o.push(d)}return o}});var zo=xt(),J=Object.freeze({getForInstance:zo.getForInstance,getByType:zo.getByType,define(t,e){return e=e||{},e.type=t,zo.register(e),t},assignAspect(t,e){if(!e){t.aspectType=$.content;return}switch(t.sourceAspect=e,e[0]){case":":t.targetAspect=e.substring(1),t.aspectType=t.targetAspect==="classList"?$.tokenList:$.property;break;case"?":t.targetAspect=e.substring(1),t.aspectType=$.booleanAttribute;break;case"@":t.targetAspect=e.substring(1),t.aspectType=$.event;break;default:t.targetAspect=e,t.aspectType=$.attribute;break}}});var nt=class{constructor(e){this.options=e}createHTML(e){return Dr.attribute(e(this))}createBehavior(){return this}};re(nt);var Gl=t=>t.nodeType===1,Vo=t=>t?e=>e.nodeType===1&&e.matches(t):Gl,Yt=class extends nt{get id(){return this._id}set id(e){this._id=e,this._controllerProperty=`${e}-c`}bind(e){let r=e.targets[this.targetNodeId];r[this._controllerProperty]=e,this.updateTarget(e.source,this.computeNodes(r)),this.observe(r),e.onUnbind(this)}unbind(e){let r=e.targets[this.targetNodeId];this.updateTarget(e.source,Fn),this.disconnect(r),r[this._controllerProperty]=null}getSource(e){return e[this._controllerProperty].source}updateTarget(e,r){e[this.options.property]=r}computeNodes(e){let r=this.getNodes(e);return"filter"in this.options&&(r=r.filter(this.options.filter)),r}};var Xl=Symbol(),oa=new WeakMap;function Ul(t){let e=Object.freeze(Object.assign(Object.assign({},t),{[Xl]:!0}));return oa.set(e,e),e}function ta(t){return t.nodeType===Node.COMMENT_NODE}function ra(t){let e=t.getAttribute("data-fe");if(e===null)return null;let r=e.trim();if(!/^\d+$/.test(r))throw _.error(R.invalidHydrationAttributeMarker,{value:e});let o=parseInt(r,10);if(o<1)throw _.error(R.invalidHydrationAttributeMarker,{value:e});return o}var Pt=Ul({attributeMarkerName:"data-fe",contentBindingStartMarker(){return"fe:b"},contentBindingEndMarker(){return"fe:/b"},repeatStartMarker(){return"fe:r"},repeatEndMarker(){return"fe:/r"},elementBoundaryStartMarker(){return"fe:e"},elementBoundaryEndMarker(){return"fe:/e"},parseAttributeBindingCount:ra,resolveAttributeBindings(t,e,r){let o=ra(t);return o!==null?{factoryIndices:Array.from({length:o},(a,i)=>e+i),nextFactoryPointer:e+o,cleanup:()=>t.removeAttribute("data-fe")}:null},resolveContentBinding(t,e,r){return t==="fe:b"?{factoryIndices:[e],nextFactoryPointer:e+1}:null},isContentBindingStartMarker(t){return t==="fe:b"},isContentBindingEndMarker(t){return t==="fe:/b"},isRepeatViewStartMarker(t){return t==="fe:r"},isRepeatViewEndMarker(t){return t==="fe:/r"},isElementBoundaryStartMarker(t){return ta(t)&&t.data==="fe:e"},isElementBoundaryEndMarker(t){return ta(t)&&t.data==="fe:/e"}}),ql=oa.get(Pt);function na(){return ql}var Jt=Symbol.for("fe-hydration");function Er(t){return t[Jt]===Jt}var aa="unknown",ia="content following `<!--fe:b-->` content binding marker",sa="matching `<!--fe:/b-->` content binding close marker",la="matching `<!--fe:/e-->` element boundary close marker";function ca(t,e){let r=e?`: ${e}`:"";return`Hydration mismatch in <${t}>${r}. Install hydrationDebugger() from "@microsoft/fast-element/hydration.js" and pass it as enableHydration({ debugger: hydrationDebugger() }) for an "Expected / Received" report including the SSR HTML snippet.`}function jo(t){return`no more attribute bindings (template defines ${t})`}function da(t){return`no more content bindings (template defines ${t})`}function ua(t,e){let r=(t??aa).toLowerCase();return ca(r,e)}var Kl={formatBindingMismatch(t,e,r,o){return{message:ua(o,void 0)}},formatStructuralError(t,e,r){return{message:ua(e,r)}}},Yl=Kl;function Mr(){return Yl}function _r(t){var e;return t?(e=t.getRootNode().host)===null||e===void 0?void 0:e.nodeName:void 0}var Wo,Go,Su=(Wo=Object.getOwnPropertyDescriptor(Object.getPrototypeOf(customElements),"define"))===null||Wo===void 0?void 0:Wo.value,Bu=(Go=Object.getOwnPropertyDescriptor(Array.prototype,Symbol.iterator))===null||Go===void 0?void 0:Go.value,Jl=new WeakMap;function pa(t){return Jl.get(Object.getPrototypeOf(t))===!0}function zr(t){return t.nodeType===8}function Ql(t){return t.nodeType===3}function ga(t){return zr(t)||Ql(t)?t.data.length:t.childNodes.length}var fa=133;function Xo(t,e){let r=document.createRange();return r.setStart(t,0),r.setEnd(e,ga(e)),r}function ha(t,e,r=t){let o=Xo(t,e),n=o.startContainer===t?document.createTreeWalker(o.commonAncestorContainer,fa):null,a=e.contains(r),i=!1;n!==null&&(n.currentNode=r);function l(d){if(n===null||!i&&d&&n.currentNode.contains(e))return null;let u=n.currentNode,c=d?n.nextSibling():n.nextNode();return i||!a||e.contains(c)?(c===e&&(a=!0),c):(n.currentNode=u,null)}return[l,()=>{if(n!==null&&!i&&(o.startContainer!==t||o.endContainer!==e||o.endOffset!==ga(e)||n.currentNode!==t&&n.currentNode!==e&&!o.intersectsNode(n.currentNode))){let d=n.currentNode;n=document.createTreeWalker(n.root,n.whatToShow,{acceptNode:u=>o.comparePoint(u,0)===0?NodeFilter.FILTER_ACCEPT:NodeFilter.FILTER_REJECT}),n.currentNode=d,i=!0}}]}function ma(t,e){let r=t.parentNode;if(r===null||r!==e.parentNode||t!==e&&!(t.compareDocumentPosition(e)&Node.DOCUMENT_POSITION_FOLLOWING)){let[i,l]=ha(t,e);return[i,l,()=>{}]}let o=t,n=null;function a(i=!1){if(n!==null)return n[0](i);if(i&&o===e)return null;let l=o;do if(i){if(l===e)return null;l=l.nextSibling}else{let d=l;for(l=l.firstChild;l===null;){if(d===e)return null;if(l=d.nextSibling,d=d.parentNode,d===r||d===null)break}}while(l!==null&&!(fa&1<<l.nodeType-1));return l!==null&&(o=l),l}return[a,()=>n?.[1](),()=>{n??(n=ha(t,e,o))}]}var Qt=class extends Error{constructor(e,r,o,n,a){super(e),this.factories=r,this.node=o,this.expected=n,this.received=a}},ba=Element.prototype.removeAttribute,va=Element.prototype.getAttribute,Zl=Element.prototype.hasAttribute;function xa(t,e,r){let o=t;for(;o!==null;){let n=Object.getOwnPropertyDescriptor(o,e);if(n!==void 0)return n.value===r;o=Object.getPrototypeOf(o)}return!1}function ka(t,e){return e?Zl.call(t,"is")||!xa(t,"removeAttribute",ba):t.localName.includes("-")||t.hasAttribute("is")||"attributeChangedCallback"in t||t.removeAttribute!==ba}function wt(t,e,r){let o=Mr().formatStructuralError(t,_r(t),r);throw new Qt(o.message,e,t,o.expected,o.received)}function ya(t,e,r){var o;let[n,a,i]=ma(t,e),l={},d={},u=na(),c=u===Pt;u!==Pt&&i();let f=rc(r),x=f,N=t;for(;N!==null;){switch(N.nodeType){case Node.ELEMENT_NODE:{let A=N,te=c&&A.localName.includes("-"),Br=te&&pa(A);if((te?!xa(A,"getAttribute",va):A.getAttribute!==va)&&i(),c){let Vt=Pt.parseAttributeBindingCount(A);if(Vt!==null){Vt>4294967295&&Pt.resolveAttributeBindings(A,x,f);for(let jt=0;jt<Vt;jt++){let Bn=r[x++];Bn||wt(N,r,jo(r.length)),Zt(Bn,N,l)}ka(A,Br)&&i(),A.removeAttribute("data-fe"),a()}break}let Ce=u.resolveAttributeBindings(A,x,f);if(Ce!==null){x=Ce.nextFactoryPointer;for(let Vt of Ce.factoryIndices){let jt=r[Vt];jt||wt(N,r,jo(r.length)),Zt(jt,N,l)}ka(A,!1)&&i(),(o=Ce.cleanup)===null||o===void 0||o.call(Ce),a()}break}case 8:{let A=N.data;if(c?A==="fe:e":u.isElementBoundaryStartMarker(N))N.data="",tc(n,r,N,u,c);else{let te;if(c){if(A!=="fe:b")break;te=x++}else{let Ce=u.resolveContentBinding(A,x,f);if(Ce===null)break;x=Ce.nextFactoryPointer,te=Ce.factoryIndices[0]}let Br=r[te];Br||wt(N,r,da(r.length)),ec(N,n,Br,r,l,d,u,c)}break}}N=n()}return{targets:l,boundaries:d}}function ec(t,e,r,o,n,a,i,l){let d=e(!0);t.data="",d===null&&wt(t,o,ia);let u=d,c=0;for(;d!==null;){if(zr(d)){if(l?d.data==="fe:b":i.isContentBindingStartMarker(d.data))c++;else if(l?d.data==="fe:/b":i.isContentBindingEndMarker(d.data)){if(c===0)break;c--}}d=e(!0)}d===null&&wt(t,o,sa),d.data="",d!==u&&d.previousSibling!==null&&(a[r.targetNodeId]={first:u,last:d.previousSibling}),Zt(r,d,n)}function tc(t,e,r,o,n){let a=0,i=t(!0);for(;i!==null;){if(zr(i)){if(n?i.data==="fe:e":o.isElementBoundaryStartMarker(i))i.data="",a++;else if((n?i.data==="fe:/e":o.isElementBoundaryEndMarker(i))&&(i.data="",a--===0))return}i=t(!0)}wt(r,e,la)}function rc(t){let e=0;for(;e<t.length&&t[e].targetNodeId==="h";)e++;return e}function Zt(t,e,r){let o=t.targetNodeId;if(o===void 0)throw new Error("Factory could not be target to the node");r[o]=e}function Ft(t,e){let r=t.parentNode,o=t,n;for(;o!==e;){if(n=o.nextSibling,!n)throw new Error(`Unmatched first/last child inside "${e.getRootNode().host.nodeName}".`);r.removeChild(o),o=n}r.removeChild(e)}var er=class{constructor(){this.index=0,this.length=0}get event(){return He.getEvent()}get isEven(){return this.index%2===0}get isOdd(){return this.index%2!==0}get isFirst(){return this.index===0}get isInMiddle(){return!this.isFirst&&!this.isLast}get isLast(){return this.index===this.length-1}eventDetail(){return this.event.detail}eventTarget(){return this.event.target}},at=class extends er{constructor(e,r,o){super(),this.fragment=e,this.factories=r,this.targets=o,this.behaviors=null,this.unbindables=[],this.source=null,this.isBound=!1,this.sourceLifetime=Ue.unknown,this._skipAttrUpdates=!1,this.isPrerendered=Promise.resolve(!1),this.isHydrated=Promise.resolve(!1),this.context=this,this.firstChild=e.firstChild,this.lastChild=e.lastChild}appendTo(e){e.appendChild(this.fragment)}insertBefore(e){if(this.fragment.hasChildNodes())e.parentNode.insertBefore(this.fragment,e);else{let r=this.lastChild;if(e.previousSibling===r)return;let o=e.parentNode,n=this.firstChild,a;for(;n!==r;)a=n.nextSibling,o.insertBefore(n,e),n=a;o.insertBefore(r,e)}}remove(){let e=this.fragment,r=this.lastChild,o=this.firstChild,n;for(;o!==r;)n=o.nextSibling,e.appendChild(o),o=n;e.appendChild(r)}dispose(){Ft(this.firstChild,this.lastChild),this.unbind()}onUnbind(e){this.unbindables.push(e)}bind(e,r=this){if(this.source===e&&this.context===r)return;let o=this.behaviors;if(o===null){this.source=e,this.context=r,this.behaviors=o=new Array(this.factories.length);let n=this.factories;for(let a=0,i=n.length;a<i;++a){let l=n[a].createBehavior();l.bind(this),o[a]=l}}else{this.source!==null&&this.evaluateUnbindables(),this.isBound=!1,this.source=e,this.context=r;for(let n=0,a=o.length;n<a;++n)o[n].bind(this)}this.isBound=!0}unbind(){!this.isBound||this.source===null||(this.evaluateUnbindables(),this.source=null,this.context=this,this.isBound=!1)}evaluateUnbindables(){let e=this.unbindables;for(let r=0,o=e.length;r<o;++r)e[r].unbind(this);e.length=0}static disposeContiguousBatch(e){if(e.length!==0){Ft(e[0].firstChild,e[e.length-1].lastChild);for(let r=0,o=e.length;r<o;++r)e[r].unbind()}}};re(at);k.defineProperty(at.prototype,"index");k.defineProperty(at.prototype,"length");var Sa,it={unhydrated:"unhydrated",hydrating:"hydrating",hydrated:"hydrated"},Uo=class extends Error{constructor(e,r,o,n,a,i){super(e),this.factory=r,this.fragment=o,this.templateString=n,this.expected=a,this.received=i}},qo=class extends er{get hydrationStage(){return this._hydrationStage}get targets(){return this._targets}get bindingViewBoundaries(){return this._bindingViewBoundaries}constructor(e,r,o,n){super(),this.firstChild=e,this.lastChild=r,this.sourceTemplate=o,this.hostBindingTarget=n,this[Sa]=Jt,this.context=this,this.source=null,this.isBound=!1,this.sourceLifetime=Ue.unknown,this.unbindables=[],this.fragment=null,this.behaviors=null,this._hydrationStage=it.unhydrated,this._bindingViewBoundaries={},this._targets={},this.factories=o.compile().factories}insertBefore(e){if(this.fragment!==null)if(this.fragment.hasChildNodes())e.parentNode.insertBefore(this.fragment,e);else{let r=this.lastChild;if(e.previousSibling===r)return;let o=e.parentNode,n=this.firstChild,a;for(;n!==r;)a=n.nextSibling,o.insertBefore(n,e),n=a;o.insertBefore(r,e)}}appendTo(e){this.fragment!==null&&e.appendChild(this.fragment)}remove(){let e=this.fragment||(this.fragment=document.createDocumentFragment()),r=this.lastChild,o=this.firstChild,n;for(;o!==r;){if(n=o.nextSibling,!n)throw new Error(`Unmatched first/last child inside "${r.getRootNode().host.nodeName}".`);e.appendChild(o),o=n}e.appendChild(r)}bind(e,r=this){if(this.source===e&&this.context===r)return;this.hydrationStage!==it.hydrated&&(this._hydrationStage=it.hydrating);let o=this.behaviors;if(o===null){this.source=e,this.context=r;try{let{targets:a,boundaries:i}=ya(this.firstChild,this.lastChild,this.factories);this._targets=a,this._bindingViewBoundaries=i}catch(a){if(a instanceof Qt){let i=this.sourceTemplate.html;typeof i!="string"&&(i=i.innerHTML),a.templateString=i}throw a}this.behaviors=o=new Array(this.factories.length);let n=this.factories;for(let a=0,i=n.length;a<i;++a){let l=n[a];if(l.targetNodeId==="h"&&this.hostBindingTarget&&Zt(l,this.hostBindingTarget,this._targets),l.targetNodeId in this.targets){let d=l.createBehavior();d.bind(this),o[a]=d}else{let d=this.sourceTemplate.html;typeof d!="string"&&(d=d.innerHTML);let u=Xo(this.firstChild,this.lastChild).cloneContents(),c=Mr().formatBindingMismatch(l,this.firstChild,this.lastChild,_r(this.firstChild));throw new Uo(c.message,l,u,d,c.expected,c.received)}}}else{this.source!==null&&this.evaluateUnbindables(),this.isBound=!1,this.source=e,this.context=r;for(let n=0,a=o.length;n<a;++n)o[n].bind(this)}this.isBound=!0,this._hydrationStage=it.hydrated}unbind(){!this.isBound||this.source===null||(this.evaluateUnbindables(),this.source=null,this.context=this,this.isBound=!1)}dispose(){Ft(this.firstChild,this.lastChild),this.unbind()}onUnbind(e){this.unbindables.push(e)}evaluateUnbindables(){let e=this.unbindables;for(let r=0,o=e.length;r<o;++r)e[r].unbind(this);e.length=0}};Sa=Jt;re(qo);function oc(t){return t.create!==void 0}function Ba(t,e){if(t.nodeType!==8){t.textContent=e;return}let r=t.$fastText;r!==void 0&&(r.textContent=e),e===""?r?.remove():(r===void 0&&(t.$fastText=r=document.createTextNode(e)),r.parentNode!==t.parentNode&&t.parentNode.insertBefore(r,t))}function nc(t,e,r,o){if(r==null&&(r=""),oc(r)){Ba(t,"");let n=t.$fastView;if(n===void 0)if(Er(o)&&Er(r)&&o.bindingViewBoundaries[this.targetNodeId]!==void 0&&o.hydrationStage!==it.hydrated){let a=o.bindingViewBoundaries[this.targetNodeId];n=r.hydrate(a.first,a.last)}else n=r.create();else t.$fastTemplate!==r&&(n.isComposed&&(n.remove(),n.unbind()),n=r.create());n.isComposed?n.needsBindOnly&&(n.needsBindOnly=!1,n.bind(o.source,o.context)):(n.isComposed=!0,n.bind(o.source,o.context),n.insertBefore(t),t.$fastView=n,t.$fastTemplate=r)}else{let n=t.$fastView;if(n!==void 0&&n.isComposed&&(n.isComposed=!1,n.remove(),n.needsBindOnly?n.needsBindOnly=!1:n.unbind()),n===void 0&&Er(o)&&o.hydrationStage!==it.hydrated){let a=o.bindingViewBoundaries[this.targetNodeId];a!==void 0&&(t.nodeType===8&&a.first===a.last&&a.first.nodeType===3?t.$fastText=a.first:Ft(a.first,a.last),delete o.bindingViewBoundaries[this.targetNodeId])}Ba(t,r)}}function ac(t,e,r){var o;let n=`${this.id}-t`,a=(o=t[n])!==null&&o!==void 0?o:t[n]={v:0,cv:Object.create(null)},i=a.cv,l=a.v,d=t[e];if(r!=null&&r.length){let u=r.split(/\s+/);for(let c=0,f=u.length;c<f;++c){let x=u[c];x!==""&&(i[x]=l,d.add(x))}}if(a.v=l+1,l!==0){l-=1;for(let u in i)i[u]===l&&d.remove(u)}}var ic={[$.attribute]:Oe.setAttribute,[$.booleanAttribute]:Oe.setBooleanAttribute,[$.property]:(t,e,r)=>t[e]=r,[$.content]:nc,[$.tokenList]:ac,[$.event]:()=>{}},be=class{constructor(e){this.updateTarget=null,this.aspectType=$.content,this.dataBinding=e}createHTML(e){return Dr.interpolation(e(this))}createBehavior(){var e;if(this.updateTarget===null){let r=ic[this.aspectType],o=(e=this.dataBinding.policy)!==null&&e!==void 0?e:this.policy;if(!r)throw _.error(R.unsupportedBindingBehavior);this.data=`${this.id}-d`,this.updateTarget=o.protect(this.targetTagName,this.aspectType,this.targetAspect,r)}return this}bind(e){var r;let o=e.targets[this.targetNodeId];switch(this.aspectType){case $.event:o[this.data]=e,o.addEventListener(this.targetAspect,this,this.dataBinding.options);break;case $.content:e.onUnbind(this);default:{let n=(r=o[this.data])!==null&&r!==void 0?r:o[this.data]=this.dataBinding.createObserver(this,this);n.target=o,n.controller=e;let a=n.bind(e);if(e._skipAttrUpdates&&(this.aspectType===$.attribute||this.aspectType===$.booleanAttribute))break;this.updateTarget(o,this.targetAspect,a,e);break}}}unbind(e){let o=e.targets[this.targetNodeId].$fastView;o!==void 0&&o.isComposed&&(o.unbind(),o.needsBindOnly=!0)}handleEvent(e){let r=e.currentTarget[this.data];if(r.isBound){He.setEvent(e);let o=this.dataBinding.evaluate(r.source,r.context);He.setEvent(null),o!==!0&&e.preventDefault()}}handleChange(e,r){let o=r.controller;if(!o.isBound)return;let n=r.target;this.updateTarget(n,this.targetAspect,r.bind(o),o)}};J.define(be,{aspected:!0});var Fa=(t,e)=>`${t}.${e}`,Na={},we={index:0,node:null};function Pa(t){t.startsWith("fast-")||_.warn(R.hostBindingWithoutHost,{name:t})}var sc=new Proxy(document.createElement("div"),{get(t,e){Pa(e);let r=Reflect.get(t,e);return Ne(r)?r.bind(t):r},set(t,e,r){return Pa(e),Reflect.set(t,e,r)}}),Ko=class{constructor(e,r,o){this.fragment=e,this.directives=r,this.policy=o,this.proto=null,this.nodeIds=new Set,this.descriptors={},this.factories=[]}addFactory(e,r,o,n,a){var i,l;this.nodeIds.has(o)||(this.nodeIds.add(o),this.addTargetDescriptor(r,o,n)),e.id=(i=e.id)!==null&&i!==void 0?i:qt(),e.targetNodeId=o,e.targetTagName=a,e.policy=(l=e.policy)!==null&&l!==void 0?l:this.policy,this.factories.push(e)}freeze(){return this.proto=Object.create(null,this.descriptors),this}addTargetDescriptor(e,r,o){let n=this.descriptors;if(r==="r"||r==="h"||n[r])return;if(!n[e]){let i=e.lastIndexOf("."),l=e.substring(0,i),d=parseInt(e.substring(i+1),10);this.addTargetDescriptor(l,e,d)}let a=Na[r];if(!a){let i=`_${r}`;Na[r]=a={get(){var l;return(l=this[i])!==null&&l!==void 0?l:this[i]=this[e].childNodes[o]}}}n[r]=a}createView(e){let r=this.fragment.cloneNode(!0),o=Object.create(this.proto);o.r=r,o.h=e??sc;for(let n of this.nodeIds)Reflect.get(o,n);return new at(r,this.factories,o)}};function $a(t,e,r,o,n,a=!1){let i=r.attributes,l=t.directives;for(let d=0,u=i.length;d<u;++d){let c=i[d],f=c.value,x=Kt.parse(f,l),N=null;x===null?a&&(N=new be(wr(()=>f,t.policy)),J.assignAspect(N,c.name)):N=Vr.aggregate(x,t.policy),N!==null&&(r.removeAttributeNode(c),d--,u--,t.addFactory(N,e,o,n,r.tagName))}}function lc(t,e,r,o,n){let a=Kt.parse(e.textContent,t.directives);if(a===null)return we.node=e.nextSibling,we.index=n+1,we;let i,l=i=e;for(let d=0,u=a.length;d<u;++d){let c=a[d];if(d!==0&&(n++,o=Fa(r,n),i=l.parentNode.insertBefore(document.createTextNode(""),l.nextSibling)),K(c))i.textContent=c;else{if(J.assignAspect(c),c instanceof be){let f=document.createComment("");i.parentNode.replaceChild(f,i),i=f}else i.textContent=" ";t.addFactory(c,r,o,n,null)}l=i}return we.index=n+1,we.node=l.nextSibling,we}function Ta(t,e,r){let o=0,n=e.firstChild;for(;n;){let a=cc(t,r,n,o);n=a.node,o=a.index}}function cc(t,e,r,o){let n=Fa(e,o);switch(r.nodeType){case 1:$a(t,e,r,n,o),Ta(t,r,n);break;case 3:return lc(t,r,e,n,o);case 8:{let a=Kt.parse(r.data,t.directives);a!==null&&t.addFactory(Vr.aggregate(a),e,n,o,null);break}}return we.index=o+1,we.node=r.nextSibling,we}function dc(t,e){if(!t||t.nodeType!==8&&t.nodeType!==3)return!1;let r=Kt.parse(t.data,e);return r!==null&&(t.nodeType===8||!K(r[0]))}var wa="TEMPLATE",Vr={compile(t,e,r=Oe.policy){let o;if(K(t)){o=document.createElement(wa),o.innerHTML=r.createHTML(t);let i=o.content.firstElementChild;i!==null&&i.tagName===wa&&(o=i)}else o=t;!o.content.firstChild&&!o.content.lastChild&&o.content.appendChild(document.createComment(""));let n=document.adoptNode(o.content),a=new Ko(n,e,r);return $a(a,"",o,"h",0,!0),(dc(n.firstChild,e)||n.childNodes.length===1&&Object.keys(e).length>0)&&n.insertBefore(document.createComment(""),n.firstChild),Ta(a,n,"r"),we.node=null,a.freeze()},setDefaultStrategy(t){this.compile=t},aggregate(t,e=Oe.policy){if(t.length===1)return t[0];let r,o=!1,n,a=t.length,i=t.map(u=>K(u)?()=>u:(r=u.sourceAspect||r,o=o||u.dataBinding.isVolatile,n=n||u.dataBinding.policy,u.dataBinding.evaluate)),l=(u,c)=>{let f="";for(let x=0;x<a;++x)f+=i[x](u,c);return f},d=new be(Fr(l,n??e,o));return J.assignAspect(d,r),d}};var tr=class extends nt{bind(e){e.source[this.options]=e.targets[this.targetNodeId]}};J.define(tr);var Le=t=>new tr(t);var uc=/([ \x09\x0a\x0c\x0d])([^\0-\x1F\x7F-\x9F "'>=/]+)([ \x09\x0a\x0c\x0d]*=[ \x09\x0a\x0c\x0d]*(?:[^ \x09\x0a\x0c\x0d"'`<>=]*|"[^"]*|'[^']*))$/,pc=Object.create(null),ve=class{constructor(e,r=pc){this.html=e,this.factories=r}createHTML(e){let r=this.factories;for(let o in r)e(r[o]);return this.html}};ve.empty=new ve("");J.define(ve);function hc(t,e,r,o=J.getForInstance(t)){if(o.aspected){let n=uc.exec(e);n!==null&&J.assignAspect(t,n[2])}return t.createHTML(r)}var rr=class t{constructor(e,r={},o){this.policy=o,this.result=null,this.html=e,this.factories=r}compile(){return this.result===null&&(this.result=Vr.compile(this.html,this.factories,this.policy)),this.result}inline(){return new ve(K(this.html)?this.html:this.html.innerHTML,this.factories)}withPolicy(e){if(this.result)throw _.error(R.cannotSetTemplatePolicyAfterCompilation);if(this.policy)throw _.error(R.onlySetTemplatePolicyOnce);return this.policy=e,this}render(e,r,o){let n=this.create(o);return n.bind(e),n.appendTo(r),n}create(e){return this.compile().createView(e)}static create(e,r,o){let n="",a=Object.create(null),i=l=>{var d;let u=(d=l.id)!==null&&d!==void 0?d:l.id=qt();return a[u]=l,u};for(let l=0,d=e.length-1;l<d;++l){let u=e[l],c=r[l],f;if(n+=u,Ne(c))c=new be(Fr(c));else if(c instanceof Xe)c=new be(c);else if(!(f=J.getForInstance(c))){let x=c;c=new be(wr(()=>x))}n+=hc(c,u,i,f)}return new t(n+e[e.length-1],a,o)}};re(rr);var C=((t,...e)=>{if(Array.isArray(t)&&Array.isArray(t.raw))return rr.create(t,e);throw _.error(R.directCallToHTMLTagNotAllowed)});C.partial=t=>new ve(t);var Aa="slotchange",or=class extends Yt{observe(e){e.addEventListener(Aa,this)}disconnect(e){e.removeEventListener(Aa,this)}getNodes(e){return e.assignedNodes(this.options)}handleEvent(e){let r=e.currentTarget;this.updateTarget(this.getSource(r),this.computeNodes(r))}};J.define(or);function ke(t){return K(t)&&(t={property:t}),new or(t)}var gc=":host([hidden]){display:none}";function W(t){return`${gc}:host{display:${t}}`}var j="var(--colorNeutralForeground1)",Ca="var(--colorNeutralForeground1Hover)",Ha="var(--colorNeutralForeground1Pressed)";var nr="var(--colorNeutralForeground2)",Ia="var(--colorNeutralForeground2Hover)",Oa="var(--colorNeutralForeground2Pressed)";var Yo="var(--colorNeutralForeground2BrandHover)",Jo="var(--colorNeutralForeground2BrandPressed)";var Ke="var(--colorNeutralForeground3)",La="var(--colorNeutralForeground3Hover)",Ra="var(--colorNeutralForeground3Pressed)";var Da="var(--colorNeutralForeground4)";var Re="var(--colorNeutralForegroundDisabled)";var jr="var(--colorNeutralForegroundOnBrand)",Ye="var(--colorNeutralForegroundInverted)",Ea="var(--colorNeutralForegroundInvertedHover)",Ma="var(--colorNeutralForegroundInvertedPressed)";var Q="var(--colorNeutralBackground1)",_a="var(--colorNeutralBackground1Hover)",za="var(--colorNeutralBackground1Pressed)";var Qo="var(--colorNeutralBackground3)";var Va="var(--colorNeutralBackgroundInverted)";var ja="var(--colorSubtleBackground)",Wa="var(--colorSubtleBackgroundHover)",Ga="var(--colorSubtleBackgroundPressed)";var pe="var(--colorTransparentBackground)",Zo="var(--colorTransparentBackgroundHover)",en="var(--colorTransparentBackgroundPressed)";var Je="var(--colorNeutralBackgroundDisabled)";var Xa="var(--colorBackgroundOverlay)";var Ua="var(--colorBrandBackground)",qa="var(--colorBrandBackgroundHover)",Ka="var(--colorBrandBackgroundPressed)";var st="var(--colorCompoundBrandBackground)",lt="var(--colorCompoundBrandBackgroundHover)",ct="var(--colorCompoundBrandBackgroundPressed)";var De="var(--colorNeutralStrokeAccessible)",Ee="var(--colorNeutralStrokeAccessibleHover)",Me="var(--colorNeutralStrokeAccessiblePressed)";var ar="var(--colorNeutralStroke1)",Wr="var(--colorNeutralStroke1Hover)",Gr="var(--colorNeutralStroke1Pressed)";var $t="var(--colorCompoundBrandStroke)",Ya="var(--colorCompoundBrandStrokeHover)",Xr="var(--colorCompoundBrandStrokePressed)",Z="var(--colorNeutralStrokeDisabled)";var ae="var(--colorTransparentStroke)",tn="var(--colorTransparentStrokeInteractive)";var xe="var(--colorStrokeFocus2)";var Ja="var(--colorPaletteRedBorder2)",Qa="var(--colorPaletteRedForeground1)";var Za="var(--borderRadiusNone)",ir="var(--borderRadiusSmall)",ie="var(--borderRadiusMedium)",ei="var(--borderRadiusLarge)",ti="var(--borderRadiusXLarge)";var _e="var(--borderRadiusCircular)",ye="var(--fontFamilyBase)";var dt="var(--fontSizeBase200)",ze="var(--fontSizeBase300)",ut="var(--fontSizeBase400)",Ur="var(--fontSizeBase500)",ri="var(--fontSizeBase600)";var he="var(--fontWeightRegular)";var Tt="var(--fontWeightSemibold)";var pt="var(--lineHeightBase200)",Qe="var(--lineHeightBase300)",At="var(--lineHeightBase400)",oi="var(--lineHeightBase500)";var qr="var(--shadow2)",Kr="var(--shadow4)";var ni="var(--shadow64)";var se="var(--strokeWidthThin)",Fe="var(--strokeWidthThick)";var ht="var(--spacingHorizontalXXS)",gt="var(--spacingHorizontalXS)",Yr="var(--spacingHorizontalSNudge)",Ct="var(--spacingHorizontalS)",ai="var(--spacingHorizontalMNudge)",ft="var(--spacingHorizontalM)",ii="var(--spacingHorizontalL)";var si="var(--spacingHorizontalXXL)";var rn="var(--spacingVerticalXXS)",li="var(--spacingVerticalXS)";var Se="var(--spacingVerticalS)";var ci="var(--spacingVerticalM)",Jr="var(--spacingVerticalL)";var Ht="var(--spacingVerticalXXL)";var di="var(--durationUltraFast)",ui="var(--durationFaster)";var Qr="var(--durationNormal)",pi="var(--durationGentle)";var Zr="var(--curveAccelerateMid)";var eo="var(--curveDecelerateMid)";var to="var(--curveEasyEase)",hi="var(--curveLinear)";var fc=D`
  ${W("inline-flex")}

  :host {
    --icon-spacing: ${Yr};
    position: relative;
    contain: layout style;
    vertical-align: middle;
    align-items: center;
    box-sizing: border-box;
    justify-content: center;
    text-align: center;
    text-decoration-line: none;
    margin: 0;
    min-height: 32px;
    outline-style: none;
    background-color: ${Q};
    color: ${j};
    border: ${se} solid ${ar};
    padding: 0 ${ft};
    min-width: 96px;
    border-radius: ${ie};
    font-size: ${ze};
    font-family: ${ye};
    font-weight: ${Tt};
    line-height: ${Qe};
    transition-duration: ${ui};
    transition-property: background, border, color;
    transition-timing-function: ${to};
    cursor: pointer;
    user-select: none;
  }

  .content {
    display: inherit;
  }

  :host(:hover) {
    background-color: ${_a};
    color: ${Ca};
    border-color: ${Wr};
  }

  :host(:hover:active) {
    background-color: ${za};
    border-color: ${Gr};
    color: ${Ha};
    outline-style: none;
  }

  :host(:focus-visible) {
    border-color: ${ae};
    outline: ${Fe} solid ${ae};
    box-shadow: ${Kr}, 0 0 0 2px ${xe};
  }

  @media screen and (prefers-reduced-motion: reduce) {
    :host {
      transition-duration: 0.01ms;
    }
  }

  ::slotted(svg) {
    font-size: 20px;
    height: 20px;
    width: 20px;
    fill: currentColor;
  }

  ::slotted([slot='start']) {
    margin-inline-end: var(--icon-spacing);
  }

  ::slotted([slot='end']),
  [slot='end'] {
    flex-shrink: 0;
    margin-inline-start: var(--icon-spacing);
  }

  :host([icon-only]) {
    min-width: 32px;
    max-width: 32px;
  }

  :host([size='small']) {
    --icon-spacing: ${gt};
    min-height: 24px;
    min-width: 64px;
    padding: 0 ${Ct};
    border-radius: ${ir};
    font-size: ${dt};
    line-height: ${pt};
    font-weight: ${he};
  }

  :host([size='small'][icon-only]) {
    min-width: 24px;
    max-width: 24px;
  }

  :host([size='large']) {
    min-height: 40px;
    border-radius: ${ei};
    padding: 0 ${ii};
    font-size: ${ut};
    line-height: ${At};
  }

  :host([size='large'][icon-only]) {
    min-width: 40px;
    max-width: 40px;
  }

  :host([size='large']) ::slotted(svg) {
    font-size: 24px;
    height: 24px;
    width: 24px;
  }

  :host(:is([shape='circular'], [shape='circular']:focus-visible)) {
    border-radius: ${_e};
  }

  :host(:is([shape='square'], [shape='square']:focus-visible)) {
    border-radius: ${Za};
  }

  :host([appearance='primary']) {
    background-color: ${Ua};
    color: ${jr};
    border-color: transparent;
  }

  :host([appearance='primary']:hover) {
    background-color: ${qa};
  }

  :host([appearance='primary']:is(:hover, :hover:active):not(:focus-visible)) {
    border-color: transparent;
  }

  :host([appearance='primary']:is(:hover, :hover:active)) {
    color: ${jr};
  }

  :host([appearance='primary']:hover:active) {
    background-color: ${Ka};
  }

  :host([appearance='primary']:focus-visible) {
    border-color: ${jr};
    box-shadow: ${qr}, 0 0 0 2px ${xe};
  }

  :host([appearance='outline']) {
    background-color: ${pe};
  }

  :host([appearance='outline']:hover) {
    background-color: ${Zo};
  }

  :host([appearance='outline']:hover:active) {
    background-color: ${en};
  }

  :host([appearance='subtle']) {
    background-color: ${ja};
    color: ${nr};
    border-color: transparent;
  }

  :host([appearance='subtle']:hover) {
    background-color: ${Wa};
    color: ${Ia};
    border-color: transparent;
  }

  :host([appearance='subtle']:hover:active) {
    background-color: ${Ga};
    color: ${Oa};
    border-color: transparent;
  }

  :host([appearance='subtle']:hover) ::slotted(svg) {
    fill: ${Yo};
  }

  :host([appearance='subtle']:hover:active) ::slotted(svg) {
    fill: ${Jo};
  }

  :host([appearance='transparent']) {
    background-color: ${pe};
    color: ${nr};
  }

  :host([appearance='transparent']:hover) {
    background-color: ${Zo};
    color: ${Yo};
  }

  :host([appearance='transparent']:hover:active) {
    background-color: ${en};
    color: ${Jo};
  }

  :host(:is([appearance='transparent'], [appearance='transparent']:is(:hover, :active))) {
    border-color: transparent;
  }
`,gi=D`
  ${fc}

  :host(:is(:disabled, [disabled], [disabled-focusable], [appearance]:disabled, [appearance][disabled], [appearance][disabled-focusable])),
  :host(:is(:disabled, [disabled], [disabled-focusable], [appearance]:disabled, [appearance][disabled], [appearance][disabled-focusable]):hover),
  :host(:is(:disabled, [disabled], [disabled-focusable], [appearance]:disabled, [appearance][disabled], [appearance][disabled-focusable]):hover:active) {
    background-color: ${Je};
    border-color: ${Z};
    color: ${Re};
    cursor: not-allowed;
  }

  :host([appearance='primary']:is(:disabled, [disabled], [disabled-focusable])),
  :host([appearance='primary']:is(:disabled, [disabled], [disabled-focusable]):is(:hover, :hover:active)) {
    border-color: transparent;
  }

  :host([appearance='outline']:is(:disabled, [disabled], [disabled-focusable])),
  :host([appearance='outline']:is(:disabled, [disabled], [disabled-focusable]):is(:hover, :hover:active)) {
    background-color: ${pe};
  }

  :host([appearance='subtle']:is(:disabled, [disabled], [disabled-focusable])),
  :host([appearance='subtle']:is(:disabled, [disabled], [disabled-focusable]):is(:hover, :hover:active)) {
    background-color: ${pe};
    border-color: transparent;
  }

  :host([appearance='transparent']:is(:disabled, [disabled], [disabled-focusable])),
  :host([appearance='transparent']:is(:disabled, [disabled], [disabled-focusable]):is(:hover, :hover:active)) {
    border-color: transparent;
    background-color: ${pe};
  }

  @media (forced-colors: active) {
    :host {
      background-color: ButtonFace;
      color: ButtonText;
    }

    :host(:is(:hover, :focus-visible)) {
      border-color: Highlight !important;
    }

    :host([appearance='primary']:not(:is(:hover, :focus-visible))) {
      background-color: Highlight;
      color: HighlightText;
      forced-color-adjust: none;
    }

    :host(
        :is(
            :disabled,
            [disabled],
            [disabled-focusable],
            [appearance]:disabled,
            [appearance][disabled],
            [appearance][disabled-focusable]
          )
      ) {
      background-color: ButtonFace;
      color: GrayText;
      border-color: ButtonText;
    }
  }
`;function $e(t){return t?typeof t=="string"?new ve(t):"inline"in t?t.inline():t:ve.empty}var It=class{};function ro(t){return C` <slot name="end" ${Le("end")}>${$e(t.end)}</slot> `.inline()}function oo(t){return C` <slot name="start" ${Le("start")}>${$e(t.start)}</slot> `.inline()}function mc(t={}){return C`
    <template
      @click="${(e,r)=>e.clickHandler(r.event)}"
      @keypress="${(e,r)=>e.keypressHandler(r.event)}"
    >
      ${oo(t)}
      <span class="content" part="content">
        <slot ${ke("defaultSlottedContent")}></slot>
      </span>
      ${ro(t)}
    </template>
  `}var fi=mc();var mi={name:Pn,registry:y.registry,styles:gi,template:fi};function no(t,...e){let r=Bt.locate(t);e.forEach(o=>{Object.getOwnPropertyNames(o.prototype).forEach(a=>{a!=="constructor"&&Object.defineProperty(t.prototype,a,Object.getOwnPropertyDescriptor(o.prototype,a))}),Bt.locate(o).forEach(a=>r.push(a))})}function g(t,e,r,o){var n=arguments.length,a=n<3?e:o===null?o=Object.getOwnPropertyDescriptor(e,r):o,i;if(typeof Reflect=="object"&&typeof Reflect.decorate=="function")a=Reflect.decorate(t,e,r,o);else for(var l=t.length-1;l>=0;l--)(i=t[l])&&(a=(n<3?i(a):n>3?i(e,r,a):i(e,r))||a);return n>3&&a&&Object.defineProperty(e,r,a),a}function Ot(t){let e=t.ownerDocument;t?.isConnected&&t?.hasAttribute("autofocus")&&t?.checkVisibility?.({contentVisibilityAuto:!0,visibilityProperty:!0})&&[null,t,e.body,e.documentElement].includes(e.activeElement)&&V.enqueue(()=>{t.focus()})}var on=class on extends Y{disabledChanged(){this.setTabIndex()}disabledFocusableChanged(e,r){this.elementInternals&&(this.elementInternals.ariaDisabled=`${!!r}`)}get form(){return this.elementInternals.form}get labels(){return Object.freeze(Array.from(this.elementInternals.labels))}typeChanged(e,r){r!==Wt.submit&&(this.formSubmissionFallbackControl?.remove(),this.shadowRoot?.querySelector('slot[name="internal"]')?.remove())}clickHandler(e){if(e&&this.disabledFocusable){e.stopImmediatePropagation();return}return this.press(),!0}connectedCallback(){super.connectedCallback(),this.elementInternals.ariaDisabled=`${!!this.disabledFocusable}`,this.setTabIndex(),Ot(this)}constructor(){super(),this.disabledFocusable=!1,this.elementInternals=this.attachInternals(),this.elementInternals.role="button"}createAndInsertFormSubmissionFallbackControl(){let e=this.formSubmissionFallbackControlSlot??document.createElement("slot");e.setAttribute("name","internal"),this.shadowRoot?.appendChild(e),this.formSubmissionFallbackControlSlot=e;let r=this.formSubmissionFallbackControl??document.createElement("button");r.style.display="none",r.setAttribute("type","submit"),r.setAttribute("slot","internal"),this.formNoValidate&&r.toggleAttribute("formnovalidate",!0),this.elementInternals.form?.id&&r.setAttribute("form",this.elementInternals.form.id),this.name&&r.setAttribute("name",this.name),this.value&&r.setAttribute("value",this.value),this.formAction&&r.setAttribute("formaction",this.formAction??""),this.formEnctype&&r.setAttribute("formenctype",this.formEnctype??""),this.formMethod&&r.setAttribute("formmethod",this.formMethod??""),this.formTarget&&r.setAttribute("formtarget",this.formTarget??""),this.append(r),this.formSubmissionFallbackControl=r}formDisabledCallback(e){this.disabled=e}keypressHandler(e){if(e&&this.disabledFocusable){e.stopImmediatePropagation();return}if(e.key==="Enter"||e.key===" "){this.click();return}return!0}press(){switch(this.type){case Wt.reset:{this.resetForm();break}case Wt.submit:{this.submitForm();break}}}resetForm(){this.elementInternals.form?.reset()}setTabIndex(){if(this.disabled){this.removeAttribute("tabindex");return}this.tabIndex=Number(this.getAttribute("tabindex")??0)<0?-1:0}submitForm(){if(!(!this.elementInternals.form||this.disabled||this.type!==Wt.submit)){if(!this.name&&!this.formAction&&!this.formEnctype&&!this.formAttribute&&!this.formMethod&&!this.formNoValidate&&!this.formTarget){this.elementInternals.form.requestSubmit();return}try{this.elementInternals.setFormValue(this.value??""),this.elementInternals.form.requestSubmit(this)}catch{this.createAndInsertFormSubmissionFallbackControl(),this.elementInternals.setFormValue(null),this.elementInternals.form.requestSubmit(this.formSubmissionFallbackControl)}}}};on.formAssociated=!0;var G=on;g([I],G.prototype,"defaultSlottedContent",void 0);g([m({mode:"boolean"})],G.prototype,"disabled",void 0);g([m({attribute:"disabled-focusable",mode:"boolean"})],G.prototype,"disabledFocusable",void 0);g([m({attribute:"formaction"})],G.prototype,"formAction",void 0);g([m({attribute:"form"})],G.prototype,"formAttribute",void 0);g([m({attribute:"formenctype"})],G.prototype,"formEnctype",void 0);g([m({attribute:"formmethod"})],G.prototype,"formMethod",void 0);g([m({attribute:"formnovalidate",mode:"boolean"})],G.prototype,"formNoValidate",void 0);g([m({attribute:"formtarget"})],G.prototype,"formTarget",void 0);g([m],G.prototype,"name",void 0);g([m],G.prototype,"type",void 0);g([m],G.prototype,"value",void 0);var sr=class extends G{};no(sr,It);sr.define(mi);var bi={email:"email",password:"password",tel:"tel",text:"text",url:"url"},vi=["date","datetime-local","email","month","number","password","search","tel","text","time","url","week"],ki=`${y.prefix}-text-input`;var Bh=CSS.supports("anchor-name: --a"),Nh="anchor"in HTMLElement.prototype,nn=CSS.supports("selector(:state(g))");var xi=new Map;function w(t){return xi.get(t)??xi.set(t,nn?`:state(${t})`:`[state--${t}]`).get(t)}function le(t,e,r){if(!(!e||!t)){if(!nn){t.shadowRoot.host.toggleAttribute(`state--${e}`,r);return}if(r??!t.states.has(e)){t.states.add(e);return}t.states.delete(e)}}var Th=w("active"),yi=w("bad-input"),v=w("checked"),Si=w("custom-error"),Ah=w("description"),Be=w("disabled"),T=":is([disabled], :disabled)",Ch=w("error"),Hh=w("flip-block"),Bi=w("focus-visible"),Ih=w("has-message"),Ze=w("indeterminate"),Oh=w("multiple"),Lh=w("open"),Ni=w("pattern-mismatch"),Rh=w("placeholder-shown"),Dh=w("pressed"),Pi=w("range-overflow"),wi=w("range-underflow"),Fi=w("required"),Eh=w("selected"),$i=w("step-mismatch"),Mh=w("submenu"),Ti=w("too-long"),Ai=w("too-short"),Ci=w("type-mismatch"),_h=w("user-invalid"),Hi=w("valid"),Ii=w("value-missing");var Oi=D`
  ${W("block")}

  :host {
    font-family: ${ye};
    font-size: ${ze};
    font-weight: ${he};
    line-height: ${Qe};
    max-width: 400px;
  }
  .label {
    display: flex;
    color: ${j};
    padding-bottom: ${li};
    flex-shrink: 0;
    padding-inline-end: ${gt};
  }

  .label[hidden],
  :host(:empty) .label {
    display: none;
  }

  .root {
    align-items: center;
    background-color: ${Q};
    border: ${se} solid ${ar};
    border-bottom-color: ${De};
    border-radius: ${ie};
    box-sizing: border-box;
    height: 32px;
    display: inline-flex;
    flex-direction: row;
    gap: ${ht};
    padding: 0 ${ai};
    position: relative;
    width: 100%;
  }

  :has(.control:user-invalid) {
    border-color: ${Ja};
  }

  .root::after {
    box-sizing: border-box;
    content: '';
    position: absolute;
    left: -1px;
    bottom: 0px;
    right: -1px;
    height: max(2px, ${ie});
    border-radius: 0 0 ${ie} ${ie};
    border-bottom: 2px solid ${$t};
    clip-path: inset(calc(100% - 2px) 1px 0px);
    transform: scaleX(0);
    transition-property: transform;
    transition-duration: ${di};
    transition-delay: ${Zr};
  }
  .control {
    width: 100%;
    height: 100%;
    box-sizing: border-box;
    color: ${j};
    border-radius: ${ie};
    background: ${pe};
    font-family: ${ye};
    font-weight: ${he};
    font-size: ${ze};
    border: none;
    vertical-align: center;
  }
  .control:focus-visible {
    outline: 0;
    border: 0;
  }
  .control::placeholder {
    color: ${Da};
  }
  :host ::slotted([slot='start']),
  :host ::slotted([slot='end']) {
    display: flex;
    align-items: center;
    justify-content: center;
    color: ${Ke};
    font-size: ${Ur};
  }
  :host ::slotted([slot='start']) {
    padding-right: ${ht};
  }
  :host ::slotted([slot='end']) {
    padding-left: ${ht};
    gap: ${gt};
  }
  :host(:hover) .root {
    border-color: ${Wr};
    border-bottom-color: ${Ee};
  }
  :host(:active) .root {
    border-color: ${Gr};
  }
  :host(:focus-within) .root {
    outline: transparent solid 2px;
    border-bottom: 0;
  }
  :host(:focus-within) .root::after {
    transform: scaleX(1);
    transition-property: transform;
    transition-duration: ${Qr};
    transition-delay: ${eo};
  }
  :host(:focus-within:active) .root:after {
    border-bottom-color: ${Xr};
  }
  :host([appearance='outline']:focus-within) .root {
    border: ${se} solid ${ar};
  }
  :host(:focus-within) .control {
    color: ${j};
  }
  :host(${T}) .root {
    background: ${pe};
    border: ${se} solid ${Z};
  }
  :host(${T}) .control::placeholder,
  :host(${T}) ::slotted([slot='start']),
  :host(${T}) ::slotted([slot='end']) {
    color: ${Re};
  }
  ::selection {
    color: ${Ye};
    background-color: ${Va};
  }
  :host([control-size='small']) .control {
    font-size: ${dt};
    font-weight: ${he};
    line-height: ${pt};
  }
  :host([control-size='small']) .root {
    height: 24px;
    gap: ${ht};
    padding: 0 ${Yr};
  }
  :host([control-size='small']) ::slotted([slot='start']),
  :host([control-size='small']) ::slotted([slot='end']) {
    font-size: ${ut};
  }
  :host([control-size='large']) .control {
    font-size: ${ut};
    font-weight: ${he};
    line-height: ${At};
  }
  :host([control-size='large']) .root {
    height: 40px;
    gap: ${Ct};
    padding: 0 ${ft};
  }
  :host([control-size='large']) ::slotted([slot='start']),
  :host([control-size='large']) ::slotted([slot='end']) {
    font-size: ${ri};
  }
  :host([appearance='underline']) .root {
    background: ${pe};
    border: 0;
    border-radius: 0;
    border-bottom: ${se} solid ${De};
  }
  :host([appearance='underline']:hover) .root {
    border-bottom-color: ${Ee};
  }
  :host([appearance='underline']:active) .root {
    border-bottom-color: ${Me};
  }
  :host([appearance='underline']:focus-within) .root {
    border: 0;
    border-bottom-color: ${Me};
  }
  :host([appearance='underline']${T}) .root {
    border-bottom-color: ${Z};
  }
  :host([appearance='filled-lighter']) .root,
  :host([appearance='filled-darker']) .root {
    border: ${se} solid ${ae};
    box-shadow: ${qr};
  }
  :host([appearance='filled-lighter']) .root {
    background: ${Q};
  }
  :host([appearance='filled-darker']) .root {
    background: ${Qo};
  }
  :host([appearance='filled-lighter']:hover) .root,
  :host([appearance='filled-darker']:hover) .root {
    border-color: ${tn};
  }
  :host([appearance='filled-lighter']:active) .root,
  :host([appearance='filled-darker']:active) .root {
    border-color: ${tn};
    background: ${Qo};
  }
`;function bc(t={}){return C`
    <template @keydown="${(e,r)=>e.keydownHandler(r.event)}">
      <label part="label" for="control" class="label" ${Le("controlLabel")}>
        <slot ${ke("defaultSlottedNodes")}></slot>
      </label>
      <div class="root" part="root">
        ${oo(t)}
        <input
          class="control"
          part="control"
          id="control"
          @change="${(e,r)=>e.changeHandler(r.event)}"
          @input="${(e,r)=>e.inputHandler(r.event)}"
          autocomplete="${e=>e.autocomplete}"
          ?disabled="${e=>e.disabled}"
          list="${e=>e.list}"
          maxlength="${e=>e.maxlength}"
          minlength="${e=>e.minlength}"
          ?multiple="${e=>e.multiple}"
          name="${e=>e.name}"
          pattern="${e=>e.pattern}"
          placeholder="${e=>e.placeholder}"
          ?readonly="${e=>e.readOnly}"
          ?required="${e=>e.required}"
          size="${e=>e.size}"
          spellcheck="${e=>e.spellcheck}"
          type="${e=>e.type}"
          value="${e=>e.value}"
          ${Le("control")}
        />
        ${ro(t)}
      </div>
    </template>
  `}var Li=bc();var Ri={name:ki,registry:y.registry,shadowOptions:{delegatesFocus:!0},styles:Oi,template:Li};var an=class an extends Y{constructor(){super(...arguments),this.type=bi.text,this.dirtyValue=!1,this.committedValue="",this.isUserInput=!1,this.elementInternals=this.attachInternals()}currentValueChanged(e,r){this.value=r}defaultSlottedNodesChanged(e,r){V.enqueue(()=>{this.controlLabel&&(this.controlLabel.hidden=!r?.some(o=>o.nodeType===Node.ELEMENT_NODE||o.nodeType===Node.TEXT_NODE&&!!o.textContent?.trim()))})}initialValueChanged(){this.dirtyValue||(this.value=this.initialValue)}readOnlyChanged(){this.$fastController.isConnected&&(this.elementInternals.ariaReadOnly=`${!!this.readOnly}`)}requiredChanged(e,r){this.$fastController.isConnected&&(this.elementInternals.ariaRequired=`${!!r}`)}controlChanged(e,r){V.enqueue(()=>{this.$fastController.isConnected&&this.setValidity()})}get validity(){return this.elementInternals.validity}get validationMessage(){return this.elementInternals.validationMessage||this.control.validationMessage}get value(){return k.track(this,"value"),this.currentValue}set value(e){this.currentValue=e,this.isUserInput||(this.committedValue=e??""),this.elementInternals&&this.control&&(this.control.value=e??"",this.setFormValue(e),this.setValidity(),k.notify(this,"value"))}get willValidate(){return this.elementInternals.willValidate}get form(){return this.elementInternals.form}changeHandler(e){return this.control.value!==this.committedValue&&this.emitChange(e),!0}emitChange(e){this.committedValue=this.control.value,this.setValidity(),this.$emit("change",e,{bubbles:!0,composed:!0})}checkValidity(){return this.elementInternals.checkValidity()}clickHandler(e){return e.target===this&&this.control?.click(),!0}connectedCallback(){super.connectedCallback(),this.setFormValue(this.value),this.setValidity(),Ot(this)}formResetCallback(){this.value=this.initialValue,this.dirtyValue=!1}implicitSubmit(){if(!this.elementInternals.form)return;if(this.elementInternals.form.elements.length===1){this.elementInternals.form.requestSubmit();return}let e=[...this.elementInternals.form.elements],r=e.find(n=>n.getAttribute("type")==="submit");if(r){r.click();return}e.filter(n=>vi.includes(n.getAttribute("type")??"")).length>1||this.elementInternals.form.requestSubmit()}inputHandler(e){this.dirtyValue=!0,this.isUserInput=!0;try{this.value=this.control.value}finally{this.isUserInput=!1}return!0}keydownHandler(e){return e.key!=="Enter"||e.isComposing||e.keyCode===229||e.composedPath()[0]!==this.control||(this.control.value!==this.committedValue&&this.emitChange(),this.implicitSubmit()),!0}select(){this.control.select(),this.$emit("select")}setCustomValidity(e){this.elementInternals.setValidity({customError:!0},e),this.reportValidity()}reportValidity(){return this.elementInternals.reportValidity()}setFormValue(e,r){this.elementInternals?.setFormValue(e,e??r)}setValidity(e,r,o){if(this.elementInternals&&this.control){if(this.disabled){this.elementInternals.setValidity({});return}this.elementInternals.setValidity(e??this.control.validity,r??this.validationMessage,o??this.control)}}};an.formAssociated=!0;var H=an;g([m],H.prototype,"autocomplete",void 0);g([m({attribute:"current-value"})],H.prototype,"currentValue",void 0);g([I],H.prototype,"defaultSlottedNodes",void 0);g([m],H.prototype,"dirname",void 0);g([m({mode:"boolean"})],H.prototype,"disabled",void 0);g([m({attribute:"form"})],H.prototype,"formAttribute",void 0);g([m({attribute:"value",mode:"fromView"})],H.prototype,"initialValue",void 0);g([m],H.prototype,"list",void 0);g([m({converter:Xt})],H.prototype,"maxlength",void 0);g([m({converter:Xt})],H.prototype,"minlength",void 0);g([m({mode:"boolean"})],H.prototype,"multiple",void 0);g([m],H.prototype,"name",void 0);g([m],H.prototype,"pattern",void 0);g([m],H.prototype,"placeholder",void 0);g([m({attribute:"readonly",mode:"boolean"})],H.prototype,"readOnly",void 0);g([m({mode:"boolean"})],H.prototype,"required",void 0);g([m({converter:Xt})],H.prototype,"size",void 0);g([m({converter:{fromView:t=>typeof t=="string"?["true",""].includes(t.trim().toLowerCase()):t,toView:t=>t==null?null:t.toString()}})],H.prototype,"spellcheck",void 0);g([m],H.prototype,"type",void 0);g([I],H.prototype,"control",void 0);g([I],H.prototype,"controlLabel",void 0);var lr=class extends H{};no(lr,It);lr.define(Ri);var Di=`${y.prefix}-checkbox`;var Ei=D`
  ${W("inline-flex")}

  :host {
    --size: 16px;
    background-color: ${Q};
    border-radius: ${ir};
    border: ${se} solid ${De};
    box-sizing: border-box;
    cursor: pointer;
    position: relative;
    width: var(--size);
  }

  :host,
  .indeterminate-indicator,
  .checked-indicator {
    aspect-ratio: 1;
  }

  :host(:hover) {
    border-color: ${Ee};
  }

  :host(:active) {
    border-color: ${Me};
  }

  :host(${v}:hover) {
    background-color: ${lt};
    border-color: ${Ya};
  }

  :host(${v}:active) {
    background-color: ${ct};
    border-color: ${Xr};
  }

  :host(:focus-visible) {
    outline: none;
  }

  :host(:not([slot='input']))::after {
    content: '';
    position: absolute;
    inset: -8px;
    box-sizing: border-box;
    outline: none;
    border: ${Fe} solid ${ae};
    border-radius: ${ie};
  }

  :host(:not([slot='input']):focus-visible)::after {
    border-color: ${xe};
  }

  .indeterminate-indicator,
  .checked-indicator {
    color: ${Ye};
    inset: 0;
    margin: auto;
    position: absolute;
  }

  ::slotted([slot='checked-indicator']),
  .checked-indicator {
    fill: currentColor;
    display: inline-flex;
    flex: 1 0 auto;
    width: 12px;
  }

  :host(:not(${v})) *:is(::slotted([slot='checked-indicator']), .checked-indicator) {
    display: none;
  }

  :host(${v}),
  :host(${Ze}) {
    border-color: ${$t};
  }

  :host(${v}),
  :host(${Ze}) .indeterminate-indicator {
    background-color: ${st};
  }

  :host(${Ze}) .indeterminate-indicator {
    border-radius: ${ir};
    position: absolute;
    width: calc(var(--size) / 2);
    inset: 0;
  }

  :host([size='large']) {
    --size: 20px;
  }

  :host([size='large']) ::slotted([slot='checked-indicator']),
  :host([size='large']) .checked-indicator {
    width: 16px;
  }

  :host([shape='circular']),
  :host([shape='circular']) .indeterminate-indicator {
    border-radius: ${_e};
  }

  :host(${T}),
  :host(${T}${v}) {
    background-color: ${Je};
    border-color: ${Z};
  }

  :host(${T}) {
    cursor: unset;
  }

  :host(${T}${Ze}) .indeterminate-indicator {
    background-color: ${Z};
  }

  :host(${T}${v}) .checked-indicator {
    color: ${Z};
  }

  @media (forced-colors: active) {
    :host {
      border-color: FieldText;
    }

    :host(:not([slot='input']:focus-visible))::after {
      border-color: Canvas;
    }

    :host(:not(${T}):hover),
    :host(${v}:not(${T}):hover),
    :host(:not([slot='input']):focus-visible)::after {
      border-color: Highlight;
    }

    .indeterminate-indicator,
    .checked-indicator {
      color: HighlightText;
    }

    :host(${v}),
    :host(${Ze}) .indeterminate-indicator {
      background-color: FieldText;
    }

    :host(${v}:not(${T}):hover),
    :host(${Ze}:not(${T}):hover) .indeterminate-indicator {
      background-color: Highlight;
    }

    :host(${T}) {
      border-color: GrayText;
    }

    :host(${T}${Ze}) .indeterminate-indicator {
      background-color: GrayText;
    }

    :host(${T}),
    :host(${T}${v}) .checked-indicator {
      color: GrayText;
    }
  }
`;var vc=C.partial(`
    <svg
        fill="currentColor"
        aria-hidden="true"
        class="checked-indicator"
        width="1em"
        height="1em"
        viewBox="0 0 12 12"
        xmlns="http://www.w3.org/2000/svg">
            <path d="M9.76 3.2c.3.29.32.76.04 1.06l-4.25 4.5a.75.75 0 0 1-1.08.02L2.22 6.53a.75.75 0 0 1 1.06-1.06l1.7 1.7L8.7 3.24a.75.75 0 0 1 1.06-.04Z" fill="currentColor"></path>
    </svg>
`),kc=C.partial(`
    <span class="indeterminate-indicator"></span>
`);function xc(t={}){return C`
    <template
      @click="${(e,r)=>e.clickHandler(r.event)}"
      @input="${(e,r)=>e.inputHandler(r.event)}"
      @keydown="${(e,r)=>e.keydownHandler(r.event)}"
      @keyup="${(e,r)=>e.keyupHandler(r.event)}"
    >
      <slot name="checked-indicator">${$e(t.checkedIndicator)}</slot>
      <slot name="indeterminate-indicator">${$e(t.indeterminateIndicator)}</slot>
    </template>
  `}var Mi=xc({checkedIndicator:vc,indeterminateIndicator:kc});var _i={name:Di,registry:y.registry,styles:Ei,template:Mi};var sn=class sn extends Y{constructor(){super(...arguments),this.initialValue="on",this._keydownPressed=!1,this.dirtyChecked=!1,this.elementInternals=this.attachInternals(),this._validationFallbackMessage="",this._value=this.initialValue}get checked(){return k.track(this,"checked"),!!this._checked}set checked(e){this._checked=e,this.setFormValue(e?this.value:null),this.setValidity(),this.setAriaChecked(),le(this.elementInternals,"checked",e),k.notify(this,"checked")}disabledChanged(e,r){this.disabled?this.removeAttribute("tabindex"):this.tabIndex=Number(this.getAttribute("tabindex")??0)<0?-1:0,this.elementInternals.ariaDisabled=this.disabled?"true":"false",le(this.elementInternals,"disabled",this.disabled)}disabledAttributeChanged(e,r){this.disabled=!!r}initialCheckedChanged(e,r){this.dirtyChecked||(this.checked=!!r)}initialValueChanged(e,r){this._value=r}requiredChanged(e,r){this.elementInternals&&(this.setValidity(),this.elementInternals.ariaRequired=this.required?"true":"false")}get form(){return this.elementInternals.form}get labels(){return Object.freeze(Array.from(this.elementInternals.labels))}get validationMessage(){if(this.elementInternals?.validationMessage)return this.elementInternals.validationMessage;if(!this._validationFallbackMessage){let e=document.createElement("input");e.type="checkbox",e.required=!0,e.checked=!1,this._validationFallbackMessage=e.validationMessage}return this._validationFallbackMessage}get validity(){return this.elementInternals.validity}get value(){return k.track(this,"value"),this._value}set value(e){this._value=e,this.elementInternals&&(this.setFormValue(e),this.setValidity()),k.notify(this,"value")}get willValidate(){return this.elementInternals.willValidate}checkValidity(){return this.elementInternals.checkValidity()}clickHandler(e){if(this.disabled)return;this.dirtyChecked=!0;let r=this.checked;return this.toggleChecked(),r!==this.checked&&(this.$emit("change"),this.$emit("input")),!0}connectedCallback(){super.connectedCallback(),this.disabled=!!this.disabledAttribute,this.setAriaChecked(),this.setValidity(),Ot(this)}inputHandler(e){return this.setFormValue(this.value),this.setValidity(),!0}keydownHandler(e){if(e.key!==" ")return!0;this._keydownPressed=!0}keyupHandler(e){if(!this._keydownPressed||e.key!==" ")return!0;this._keydownPressed=!1,this.click()}formResetCallback(){this.checked=this.initialChecked??!1,this.dirtyChecked=!1,this.setValidity()}reportValidity(){return this.elementInternals.reportValidity()}setAriaChecked(e=this.checked){this.elementInternals&&(this.elementInternals.ariaChecked=e?"true":"false")}setFormValue(e,r){this.elementInternals?.setFormValue(e,e??r)}setCustomValidity(e){this.elementInternals.setValidity({customError:!0},e),this.setValidity()}setValidity(e,r,o){if(this.elementInternals){if(this.disabled||!this.required){this.elementInternals.setValidity({});return}this.elementInternals.setValidity({valueMissing:!!this.required&&!this.checked,...e},r??this.validationMessage,o)}}toggleChecked(e=!this.checked){this.checked=e}};sn.formAssociated=!0;var ee=sn;g([I],ee.prototype,"disabled",void 0);g([m({attribute:"disabled",mode:"boolean"})],ee.prototype,"disabledAttribute",void 0);g([m({attribute:"form"})],ee.prototype,"formAttribute",void 0);g([m({attribute:"checked",mode:"boolean"})],ee.prototype,"initialChecked",void 0);g([m({attribute:"value",mode:"fromView"})],ee.prototype,"initialValue",void 0);g([m],ee.prototype,"name",void 0);g([m({mode:"boolean"})],ee.prototype,"required",void 0);var cr=class extends ee{indeterminateChanged(e,r){this.setAriaChecked(),le(this.elementInternals,"indeterminate",r)}constructor(){super(),this.elementInternals.role="checkbox"}setAriaChecked(e=this.checked){if(this.indeterminate){this.elementInternals.ariaChecked="mixed";return}super.setAriaChecked(e)}toggleChecked(e=!this.checked){this.indeterminate=!1,super.toggleChecked(e)}};g([I],cr.prototype,"indeterminate",void 0);cr.define(_i);var zi=`${y.prefix}-switch`;var Vi=D`
  ${W("inline-flex")}

  :host {
    box-sizing: border-box;
    align-items: center;
    flex-direction: row;
    outline: none;
    user-select: none;
    contain: content;
    padding: 0 ${ht};
    width: 40px;
    height: 20px;
    background-color: ${pe};
    border: 1px solid ${De};
    border-radius: ${_e};
  }

  :host(:enabled) {
    cursor: pointer;
  }

  :host(:hover) {
    background: none;
    border-color: ${Ee};
  }
  :host(:active) {
    border-color: ${Me};
  }
  :host(${T}),
  :host([readonly]) {
    border: 1px solid ${Z};
    background-color: none;
    pointer: default;
  }
  :host(${v}) {
    background: ${st};
    border-color: ${st};
  }
  :host(${v}:hover) {
    background: ${lt};
    border-color: ${lt};
  }
  :host(${v}:active) {
    background: ${ct};
    border-color: ${ct};
  }
  :host(${v}${T}) {
    background: ${Je};
    border-color: ${Z};
  }
  .checked-indicator {
    height: 14px;
    width: 14px;
    border-radius: 50%;
    margin-inline-start: 0;
    background-color: ${Ke};
    transition-duration: ${Qr};
    transition-timing-function: ${to};
    transition-property: margin-inline-start;
  }
  :host(${v}) .checked-indicator {
    background-color: ${Ye};
    margin-inline-start: calc(100% - 14px);
  }
  :host(${v}:hover) .checked-indicator {
    background: ${Ea};
  }
  :host(${v}:active) .checked-indicator {
    background: ${Ma};
  }
  :host(:hover) .checked-indicator {
    background-color: ${La};
  }
  :host(:active) .checked-indicator {
    background-color: ${Ra};
  }
  :host(${T}) .checked-indicator,
  :host([readonly]) .checked-indicator {
    background: ${Re};
  }
  :host(${v}${T}) .checked-indicator {
    background: ${Re};
  }

  :host(:focus-visible) {
    outline: none;
  }

  :host(:not([slot='input']):focus-visible) {
    border-color: ${ae};
    outline: ${Fe} solid ${ae};
    outline-offset: 1px;
    box-shadow: ${Kr}, 0 0 0 2px ${xe};
  }

  @media (forced-colors: active) {
    :host {
      border-color: InactiveBorder;
    }
    :host(${v}),
    :host(${v}:active),
    :host(${v}:hover) {
      background: Highlight;
      border-color: Highlight;
    }
    .checked-indicator,
    :host(:hover) .checked-indicator,
    :host(:active) .checked-indicator {
      background-color: CanvasText;
    }
    :host(${v}) .checked-indicator,
    :host(${v}:hover) .checked-indicator,
    :host(${v}:active) .checked-indicator {
      background-color: HighlightText;
    }
    :host(${T}) .checked-indicator,
    :host(${v}${T}) .checked-indicator {
      background-color: GrayText;
    }
  }
`;function yc(t={}){return C`
    <template
      @click="${(e,r)=>e.clickHandler(r.event)}"
      @input="${(e,r)=>e.inputHandler(r.event)}"
      @keydown="${(e,r)=>e.keydownHandler(r.event)}"
      @keyup="${(e,r)=>e.keyupHandler(r.event)}"
    >
      <slot name="switch">${$e(t.switch)}</slot>
    </template>
  `}var ji=yc({switch:'<span class="checked-indicator" part="checked-indicator"></span>'});var Wi={name:zi,registry:y.registry,styles:Vi,template:ji};var ao=class extends ee{constructor(){super(),this.elementInternals.role="switch"}};ao.define(Wi);var Gi=`${y.prefix}-radio`;var Xi=D`
  ${W("inline-flex")}

  :host {
    --size: 16px;
    aspect-ratio: 1;
    background-color: ${Q};
    border: ${se} solid ${De};
    border-radius: ${_e};
    box-sizing: border-box;
    position: relative;
    width: var(--size);
  }

  :host([size='large']) {
    --size: 20px;
  }

  .checked-indicator {
    aspect-ratio: 1;
    border-radius: ${_e};
    color: ${Ye};
    inset: 0;
    margin: auto;
    position: absolute;
    width: calc(var(--size) * 0.625);
  }

  :host(:not([slot='input']))::after {
    content: '' / '';
    position: absolute;
    display: block;
    inset: -8px;
    box-sizing: border-box;
    outline: none;
    border: ${Fe} solid ${ae};
    border-radius: ${ie};
  }

  :host(:not([slot='input']):focus-visible)::after {
    border-color: ${xe};
  }

  :host(:hover) {
    border-color: ${Ee};
  }

  :host(${v}) {
    border-color: ${$t};
  }

  :host(${v}) .checked-indicator {
    background-color: ${st};
  }

  :host(${v}:hover) .checked-indicator {
    background-color: ${lt};
  }

  :host(:active) {
    border-color: ${Me};
  }

  :host(${v}:active) .checked-indicator {
    background-color: ${ct};
  }

  :host(:focus-visible) {
    outline: none;
  }

  :host(${Be}) {
    background-color: ${Je};
    border-color: ${Z};
  }

  :host(${v}${Be}) .checked-indicator {
    background-color: ${Z};
  }

  @media (forced-colors: active) {
    :host {
      border-color: FieldText;
    }

    :host(:not([slot='input']:focus-visible))::after {
      border-color: Canvas;
    }

    :host(:not(${Be}):hover),
    :host(:not([slot='input']):focus-visible)::after {
      border-color: Highlight;
    }

    .checked-indicator {
      color: HighlightText;
    }

    :host(${v}) .checked-indicator {
      background-color: FieldText;
    }

    :host(${v}:not(${Be}):hover) .checked-indicator {
      background-color: Highlight;
    }

    :host(${Be}) {
      border-color: GrayText;
      color: GrayText;
    }

    :host(${Be}${v}) .checked-indicator {
      background-color: GrayText;
    }
  }
`;var Sc=C.partial(`
    <span part="checked-indicator" class="checked-indicator" role="presentation"></span>
`);function Bc(t={}){return C`
    <template
      @click="${(e,r)=>e.clickHandler(r.event)}"
      @keydown="${(e,r)=>e.keydownHandler(r.event)}"
      @keyup="${(e,r)=>e.keyupHandler(r.event)}"
    >
      <slot name="checked-indicator">${$e(t.checkedIndicator)}</slot>
    </template>
  `}var Ui=Bc({checkedIndicator:Sc});var qi={name:Gi,registry:y.registry,styles:Xi,template:Ui};var ln=class ln extends ee{constructor(){super(),this.elementInternals.role="radio"}disabledChanged(e,r){super.disabledChanged(e,r),this.$emit("disabled",r,{bubbles:!0})}requiredChanged(){}setFormValue(){}setValidity(){this.elementInternals.setValidity({})}toggleChecked(e=!0){super.toggleChecked(e)}};ln.elementIdentity="radio";var io=ln;io.define(qi);var Ki={horizontal:"horizontal",vertical:"vertical"};var cn=Ki,Yi=`${y.prefix}-radio-group`;var Ji=D`
  ${W("flex")}

  :host {
    -webkit-tap-highlight-color: transparent;
    cursor: pointer;
    gap: ${Jr};
  }

  :host([orientation='vertical']) {
    flex-direction: column;
    justify-content: flex-start;
  }

  :host([orientation='horizontal']) {
    flex-direction: row;
  }

  ::slotted(*) {
    color: ${Ke};
  }

  ::slotted(:hover) {
    color: ${nr};
  }

  ::slotted(:active) {
    color: ${j};
  }

  ::slotted(${Be}) {
    color: ${Re};
  }

  ::slotted(${v}) {
    color: ${j};
  }

  :host([slot='input']) {
    margin: ${Se} ${Ct};
  }
`;function Nc(){return C`
    <template
      @disabled="${(t,e)=>t.disabledRadioHandler(e.event)}"
      @change="${(t,e)=>t.changeHandler(e.event)}"
      @click="${(t,e)=>t.clickHandler(e.event)}"
      @focusin="${(t,e)=>t.focusinHandler(e.event)}"
      @keydown="${(t,e)=>t.keydownHandler(e.event)}"
    >
      <slot ${ke("slottedRadios")}></slot>
    </template>
  `}var Qi=Nc();var Zi={name:Yi,registry:y.registry,styles:Ji,template:Qi};var Lt={INFERRED_ROLE:"data-fg-ir",ITEM:"data-fg-item",AUTHOR_TABINDEX:"data-fg-ati",SEGMENT:"data-fg-seg",SEGMENT_START:"data-fg-segs"},Ve={TOOLBAR:"toolbar",TABLIST:"tablist",RADIOGROUP:"radiogroup",LISTBOX:"listbox",MENU:"menu",MENUBAR:"menubar",NONE:"none"},_f=[Ve.TOOLBAR,Ve.TABLIST,Ve.RADIOGROUP,Ve.LISTBOX,Ve.MENU,Ve.MENUBAR,Ve.NONE];function so(t,e){return t.contains(e)}function es(){return"focusgroup"in(globalThis?.HTMLElement?.prototype??{})||"focusGroup"in(globalThis?.HTMLElement?.prototype??{})}function ts(t,e,r){let o="forward",n="backward",a="block",i="inline";if(Pc(t.composedPath()[0]))return t.key==="Tab"?t.shiftKey?n:o:null;if(t.shiftKey||t.ctrlKey||t.metaKey)return null;let{writingMode:l,direction:d}=window.getComputedStyle(e),u=!l.startsWith("horizontal-"),c=d==="rtl",f=u?a:i,x=u?i:a,N=u?l.endsWith("-rl")!==c:c,A=u&&c,te={ArrowUp:{axis:x,dir:A?o:n},ArrowDown:{axis:x,dir:A?n:o},ArrowLeft:{axis:f,dir:N?o:n},ArrowRight:{axis:f,dir:N?n:o},Home:{dir:"start"},End:{dir:"end"}}[t.key];return!te||r&&te.axis&&te.axis!==r?null:te.dir}function Pc(t){return t?.nodeType===Node.ELEMENT_NODE&&(["INPUT","TEXTAREA","SELECT"].includes(t.nodeName)&&!["checkbox","radio"].includes(t.getAttribute("type"))||t.isContentEditable||["AUDIO","VIDEO"].includes(t.nodeName)&&t.hasAttribute("controls")||["IFRAME","OBJECT"].includes(t.nodeName))}globalThis.__FOCUSGROUP_POLYFILL__??(globalThis.__FOCUSGROUP_POLYFILL__={o:new Set,b:!1});var rs=globalThis.__FOCUSGROUP_POLYFILL__;var wc=rs.o;function lo(){for(let t of wc)t.takeRecords()}var M,F,je,dr,Rt,bt,ge,X,We,vt,ur,Dt,Et,P,dn,un,pn,ns,as,is,hn,mt,gn,os,fn=(os=class{constructor(t,e,r={}){q(this,P);q(this,M);q(this,F);q(this,je,null);q(this,dr);q(this,Rt,!1);q(this,bt,!0);q(this,ge);q(this,X,null);q(this,We,!1);q(this,vt,null);q(this,ur,new AbortController);q(this,Dt);q(this,Et);var n;if(es()||!t)return;L(this,M,t),L(this,F,e),L(this,Dt,r.decorateOwner),L(this,Et,r.decorateItem),E(this,P,dn).call(this,r.definition),(n=h(this,Dt))==null||n.call(this,h(this,M),h(this,je)),E(this,P,un).call(this);let o={signal:h(this,ur).signal};h(this,M).addEventListener("keydown",E(this,P,ns).bind(this),o),h(this,M).addEventListener("focusin",E(this,P,as).bind(this),o),h(this,M).addEventListener("focusout",E(this,P,is).bind(this),o)}disconnect(){E(this,P,mt).call(this),h(this,ur).abort(),h(this,F)?.disconnect?.(),L(this,M,null)}update(t={}){var e;if(h(this,M)){if(t.definition!==void 0&&(E(this,P,dn).call(this,t.definition),(e=h(this,Dt))==null||e.call(this,h(this,M),h(this,je))),t.authorTabindexChanges)for(let r of t.authorTabindexChanges)r.setAttribute(Lt.AUTHOR_TABINDEX,r.getAttribute("tabindex")??"none");E(this,P,pn).call(this),E(this,P,un).call(this)}}},M=new WeakMap,F=new WeakMap,je=new WeakMap,dr=new WeakMap,Rt=new WeakMap,bt=new WeakMap,ge=new WeakMap,X=new WeakMap,We=new WeakMap,vt=new WeakMap,ur=new WeakMap,Dt=new WeakMap,Et=new WeakMap,P=new WeakSet,dn=function(t){L(this,je,t?.behavior??null),L(this,Rt,t?.wrap??!1),L(this,dr,t?.axis),L(this,bt,t?.memory??!0),h(this,bt)||L(this,X,null)},un=function(){var e;if(!h(this,je)||h(this,je)===Ve.NONE){E(this,P,pn).call(this);return}h(this,F).decorate?.();for(let{element:r,segmentBoundary:o}of h(this,F).items())(e=h(this,Et))==null||e.call(this,r,h(this,je)),r.setAttribute(Lt.AUTHOR_TABINDEX,r.getAttribute("tabindex")??"none"),r.tabIndex=o?0:-1;(!h(this,X)?.isConnected||!(h(this,F).isItem?.(h(this,X))??h(this,F).contains(h(this,X))))&&L(this,X,null);let t=h(this,X)??h(this,F).start??h(this,F).first?.()??null;t&&(t.tabIndex=0,L(this,ge,t),E(this,P,mt).call(this),E(this,P,hn).call(this,t)),h(this,F).flush?.()},pn=function(){var e;E(this,P,mt).call(this);let t=!1;for(let{element:r}of h(this,F).items()){t=!0,(e=h(this,Et))==null||e.call(this,r,null);let o=r.getAttribute(Lt.AUTHOR_TABINDEX);o&&(o==="none"?r.removeAttribute("tabindex"):r.setAttribute("tabindex",o),r.removeAttribute(Lt.AUTHOR_TABINDEX))}h(this,F).undecorate?.(),t&&h(this,F).flush?.()},ns=function(t){let e=t.composedPath()[0];if(t.defaultPrevented||e===h(this,M)||!h(this,F).contains(e))return;let r;switch(ts(t,e,h(this,dr))){case"start":r=h(this,F).first();break;case"end":r=h(this,F).last();break;case"forward":r=h(this,F).next(e),!r&&h(this,Rt)&&(r=h(this,F).first());break;case"backward":r=h(this,F).previous(e),!r&&h(this,Rt)&&(r=h(this,F).last());break}r&&r!==e&&(E(this,P,gn).call(this,e,r,!0),L(this,X,r),t.preventDefault())},as=function(t){let e=t.composedPath()[0];if(e===h(this,M)&&h(this,We)&&(!t.relatedTarget||!so(h(this,M),t.relatedTarget))){let o=h(this,X)||h(this,ge);E(this,P,mt).call(this),o&&o.focus(),t.stopPropagation();return}if(!h(this,F).contains(e))return;h(this,We)&&E(this,P,mt).call(this);let r=h(this,X);if(L(this,X,e),r!==e&&e.tabIndex<0){let o=r??h(this,ge);o&&E(this,P,gn).call(this,o,e)}},is=function(t){if(!t.relatedTarget||!so(h(this,M),t.relatedTarget)){let o=h(this,bt)?h(this,X)||h(this,ge):h(this,ge);o&&E(this,P,hn).call(this,o)}if(t.relatedTarget&&so(h(this,M),t.relatedTarget)||h(this,bt)||!h(this,ge))return;let e=h(this,X);L(this,X,null);let r=h(this,F).start??h(this,F).first?.()??null;if(e!==h(this,ge)||r!==h(this,ge)){for(let{element:o,segmentBoundary:n}of h(this,F).items())o.tabIndex=n?0:-1;r&&(r.tabIndex=0,L(this,ge,r)),h(this,F).flush?.()}},hn=function(t){let e=(t.assignedSlot??t).getRootNode(),r=e instanceof ShadowRoot&&e.host.hasAttribute(Lt.AUTHOR_TABINDEX);h(this,We)||!r||(L(this,vt,h(this,M).getAttribute("tabindex")),h(this,M).tabIndex=0,L(this,We,!0),lo())},mt=function(){h(this,We)&&(h(this,vt)!==null?h(this,M).setAttribute("tabindex",h(this,vt)):h(this,M).removeAttribute("tabindex"),L(this,We,!1),L(this,vt,null),h(this,F).flush?.(),lo())},gn=function(t,e,r=!1){e.tabIndex=0,r&&e.focus(),t.tabIndex=h(this,F).sameSegment?.(t,e)??!0?-1:0,E(this,P,mt).call(this),lo()},os);var co=class{constructor(e,r){this.getItems=e,this.getStart=r}get start(){return this.getStart?.()??null}first(){return this.getItems()[0]??null}last(){let e=this.getItems();return e[e.length-1]??null}next(e){let r=this.getItems(),o=r.indexOf(e);return o===-1?null:r[o+1]??null}previous(e){let r=this.getItems(),o=r.indexOf(e);return o<=0?null:r[o-1]??null}*items(){for(let e of this.getItems())yield{element:e}}contains(e){return this.getItems().includes(e)}};var uo=class uo extends Y{checkedIndexChanged(e,r){this.enabledRadios&&this.checkRadio(r)}disabledChanged(e,r){this.radios&&(this.checkedIndex=-1,this.radios?.forEach(o=>{o.disabled=!!o.disabledAttribute||!!this.disabled}))}initialValueChanged(e,r){this.value=r??""}nameChanged(e,r){this.isConnected&&r&&this.radios?.forEach(o=>{o.name=this.name})}orientationChanged(e,r){this.elementInternals.ariaOrientation=this.orientation??cn.horizontal}connectedCallback(){super.connectedCallback(),this.hasAttribute("focusgroup")||this.setAttribute("focusgroup","radiogroup wrap")}radiosChanged(e,r){let o=r?.length;if(!o)return;!this.name&&r.every(i=>i.name===r[0].name)&&(this.name=r[0].name);let n=this.enabledRadios.findLastIndex(i=>i.initialChecked);r.forEach((i,l)=>{i.ariaPosInSet=`${l+1}`,i.ariaSetSize=`${o}`,this.initialValue&&!this.dirtyState?i.checked=i.value===this.initialValue:i.checked=l===n,i.name=this.name??i.name,i.disabled=!!this.disabled||!!i.disabledAttribute,i.toggleAttribute("focusgroupstart",i.checked&&!i.disabled)}),!this.dirtyState&&this.initialValue&&(this.value=this.initialValue),(!this.value||this.value&&typeof this.checkedIndex!="number"&&n>=0)&&(this.checkedIndex=n);let a=r.map(i=>i.id).join(" ").trim();a&&this.setAttribute("aria-owns",a)}requiredChanged(e,r){this.elementInternals.ariaRequired=r?"true":null,this.setValidity()}slottedRadiosChanged(e,r){V.enqueue(()=>{this.radios=[...this.querySelectorAll("*")].filter(o=>"elementIdentity"in o.constructor&&o.constructor.elementIdentity==="radio")})}get enabledRadios(){return this.disabled?[]:this.radios?.filter(e=>!e.disabled)??[]}get validationMessage(){if(this.elementInternals.validationMessage)return this.elementInternals.validationMessage;if(this.enabledRadios?.[0]?.validationMessage)return this.enabledRadios[0].validationMessage;if(!this._validationFallbackMessage){let e=document.createElement("input");e.type="radio",e.required=!0,e.checked=!1,this._validationFallbackMessage=e.validationMessage}return this._validationFallbackMessage}get validity(){return this.elementInternals.validity}get value(){return k.notify(this,"value"),this.enabledRadios.find(e=>e.checked)?.value??null}set value(e){let r=this.enabledRadios.findIndex(o=>o.value===e);this.checkedIndex=r,this.$fastController.isConnected&&(this.setFormValue(e),this.setValidity()),k.track(this,"value")}changeHandler(e){if(this===e.target)return!0;this.dirtyState=!0;let r=this.enabledRadios.indexOf(e.target);return this.checkRadio(r),this.radios?.filter(o=>o.disabled)?.forEach(o=>{o.checked=!1}),!0}checkRadio(e=this.checkedIndex,r=!1){let o=this.checkedIndex;this.enabledRadios.forEach((n,a)=>{let i=a===e;n.checked=i,i&&(o=a,r&&n.$emit("change"))}),this.checkedIndex=o,this.setFormValue(this.value),this.setValidity()}checkValidity(){return this.elementInternals.checkValidity()}clickHandler(e){return this===e.target&&this.enabledRadios[Math.max(0,this.checkedIndex)]?.focus(),!0}constructor(){super(),this.isNavigating=!1,this.dirtyState=!1,this.elementInternals=this.attachInternals(),this.elementInternals.role="radiogroup",this.elementInternals.ariaOrientation=this.orientation??cn.horizontal}focus(){this.enabledRadios[Math.max(0,this.checkedIndex)]?.focus()}formResetCallback(){this.dirtyState=!1,this.checkedIndex=-1,this.setFormValue(this.value),this.setValidity()}focusinHandler(e){if(!this.disabled&&(this.isNavigating||this.value)){this.radios?.forEach(o=>{o.disabled&&o.checked&&(o.checked=!1)});let r=this.enabledRadios.indexOf(e.target);r>-1&&this.checkRadio(r,!0),this.isNavigating=!1}return!0}keydownHandler(e){switch(e.key){case"ArrowUp":case"ArrowDown":case"ArrowLeft":case"ArrowRight":case"Home":case"End":this.isNavigating=!0;break;case" ":this.checkRadio();break}return!0}disabledRadioHandler(e){e.detail===!0&&e.target.checked&&(this.checkedIndex=-1)}reportValidity(){return this.elementInternals.reportValidity()}setFormValue(e,r){this.elementInternals.setFormValue(e,e??r)}setValidity(e,r,o){if(this.$fastController.isConnected){if(!(this.required&&!this.value&&!this.disabled)){this.enabledRadios?.forEach(l=>{l.elementInternals.setValidity({})});return}let a={valueMissing:!0,...e},i=r??this.validationMessage;this.enabledRadios?.forEach((l,d)=>{d===0?l.elementInternals.setValidity(a,i,l):l.elementInternals.setValidity({})})}}};uo.elementIdentity="radio-group",uo.formAssociated=!0;var fe=uo;g([I],fe.prototype,"checkedIndex",void 0);g([m({attribute:"disabled",mode:"boolean"})],fe.prototype,"disabled",void 0);g([m({attribute:"value",mode:"fromView"})],fe.prototype,"initialValue",void 0);g([m],fe.prototype,"name",void 0);g([m],fe.prototype,"orientation",void 0);g([I],fe.prototype,"radios",void 0);g([m({mode:"boolean"})],fe.prototype,"required",void 0);g([I],fe.prototype,"slottedRadios",void 0);var po=class extends fe{disconnectedCallback(){this.fg?.disconnect(),super.disconnectedCallback()}radiosChanged(e,r){super.radiosChanged(e,r),this.fgItems??(this.fgItems=new co(()=>this.enabledRadios?.filter(o=>!o.hidden)??[],()=>this.enabledRadios?.find(o=>o.checked)??null)),this.fg?this.fg.update():this.fg=new fn(this,this.fgItems,{definition:{behavior:"radiogroup",axis:void 0,wrap:!0}})}};po.define(Zi);var ce={badInput:"bad-input",customError:"custom-error",patternMismatch:"pattern-mismatch",rangeOverflow:"range-overflow",rangeUnderflow:"range-underflow",stepMismatch:"step-mismatch",tooLong:"too-long",tooShort:"too-short",typeMismatch:"type-mismatch",valueMissing:"value-missing",valid:"valid"},ss=`${y.prefix}-field`;var ls=D`
  ${W("inline-grid")}

  :host {
    color: ${j};
    align-items: center;
    gap: 0 ${ft};
    justify-items: start;
    grid-template-areas: 'label' 'input' 'message';
    row-gap: ${rn};
  }

  :has([slot='message']) {
    color: ${j};
    row-gap: ${Se};
  }

  :not(::slotted([slot='label'])) {
    gap: 0;
  }

  :host([label-position='before']) {
    grid-template-areas: 'label input' 'label message';
  }

  :host([label-position='after']) {
    gap: 0;
    grid-template-areas: 'input label' 'message message';
    grid-template-columns: auto 1fr;
  }

  :host([label-position='after']) ::slotted([slot='input']) {
    margin-inline-end: ${ft};
  }

  :host([label-position='below']) {
    grid-template-areas: 'input' 'label' 'message';
    justify-items: center;
  }

  :host([label-position='below']) ::slotted([slot='label']) {
    margin-block-start: ${ci};
  }

  :host(${Fi}) ::slotted([slot='label'])::after {
    content: '*' / '';
    color: ${Qa};
    margin-inline-start: ${gt};
  }

  ::slotted([slot='input']) {
    grid-area: input;
  }

  ::slotted([slot='message']) {
    color: ${Ke};
    font-family: ${ye};
    font-size: ${dt};
    font-weight: ${he};
    grid-area: message;
    line-height: ${pt};
    margin-block-start: ${rn};
  }

  :host(${Bi}:focus-within) {
    border-radius: ${ie};
    outline: ${Fe} solid ${xe};
  }

  ::slotted(label),
  ::slotted([slot='label']) {
    cursor: inherit;
    display: inline-flex;
    font-family: ${ye};
    font-size: ${ze};
    font-weight: ${he};
    grid-area: label;
    line-height: ${Qe};
    justify-self: stretch;
    user-select: none;
  }

  :host([size='small']) ::slotted(label) {
    font-size: ${dt};
    line-height: ${pt};
  }

  :host([size='large']) ::slotted(label) {
    font-size: ${ut};
    line-height: ${At};
  }

  :host([size='large']) ::slotted(label),
  :host([weight='semibold']) ::slotted(label) {
    font-weight: ${Tt};
  }

  :host(${Be}) {
    cursor: default;
  }

  ::slotted([flag]) {
    display: none;
  }

  :host(${yi}) ::slotted([flag='${ce.badInput}']),
  :host(${Si}) ::slotted([flag='${ce.customError}']),
  :host(${Ni}) ::slotted([flag='${ce.patternMismatch}']),
  :host(${Pi}) ::slotted([flag='${ce.rangeOverflow}']),
  :host(${wi}) ::slotted([flag='${ce.rangeUnderflow}']),
  :host(${$i}) ::slotted([flag='${ce.stepMismatch}']),
  :host(${Ti}) ::slotted([flag='${ce.tooLong}']),
  :host(${Ai}) ::slotted([flag='${ce.tooShort}']),
  :host(${Ci}) ::slotted([flag='${ce.typeMismatch}']),
  :host(${Ii}) ::slotted([flag='${ce.valueMissing}']),
  :host(${Hi}) ::slotted([flag='${ce.valid}']) {
    display: block;
  }
`;var cs=C`
  <template
    @click="${(t,e)=>t.clickHandler(e.event)}"
    @change="${(t,e)=>t.changeHandler(e.event)}"
    @focusin="${(t,e)=>t.focusinHandler(e.event)}"
    @focusout="${(t,e)=>t.focusoutHandler(e.event)}"
  >
    <slot name="label" part="label" ${ke("labelSlot")}></slot>
    <slot name="input" part="input" ${ke("slottedInputs")}></slot>
    <slot name="message" part="message" ${ke({property:"messageSlot",filter:Vo("[flag]")})}></slot>
  </template>
`;var ds={name:ss,registry:y.registry,shadowOptions:{delegatesFocus:!0},styles:ls,template:cs};var Fc=0;function pr(t="id-"){let e=`${t}${Fc++}`;return document.getElementById(e)?pr(t):e}var et=class extends Y{get slottedInputObserver(){return this._slottedInputObserver??(this._slottedInputObserver=new MutationObserver(()=>{this.setStates()})),this._slottedInputObserver}labelSlotChanged(e,r){r&&this.input&&(this.setLabelProperties(),this.setStates())}messageSlotChanged(e,r){le(this.elementInternals,"has-message",!!r.length)}slottedInputsChanged(e,r){let o=r?.filter(n=>n.nodeType===Node.ELEMENT_NODE)??[];o?.length&&(this.input=o?.[0])}inputChanged(e,r){r&&(this.setStates(),this.setLabelProperties(),this.slottedInputObserver.observe(r,{attributes:!0,attributeFilter:["disabled","required","readonly"],subtree:!0}))}changeHandler(e){return this.setStates(),this.setValidationStates(),!0}clickHandler(e){return this===e.target&&this.input.click(),!0}constructor(){super(),this.labelSlot=[],this.elementInternals=this.attachInternals(),this.elementInternals.role="presentation"}connectedCallback(){super.connectedCallback(),this.addEventListener("invalid",this.invalidHandler,{capture:!0})}disconnectedCallback(){this.slottedInputObserver.disconnect(),this.removeEventListener("invalid",this.invalidHandler,{capture:!0}),super.disconnectedCallback()}focusinHandler(e){return this.matches(":focus-within:has(> :focus-visible)")&&le(this.elementInternals,"focus-visible",!0),!0}focusoutHandler(e){return le(this.elementInternals,"focus-visible",!1),!0}invalidHandler(e){this.messageSlot.length&&e.preventDefault(),this.setValidationStates()}async setLabelProperties(){let e=await this.getLabelableInput();e&&(e.id||(e.id=pr("input")),this.labelSlot?.forEach(r=>{r instanceof HTMLLabelElement&&(r.htmlFor||(r.htmlFor=e.id),r.id||(r.id=`${e.id}--label`),e.setAttribute("aria-labelledby",r.id))}))}getLabelableInput(){return new Promise(e=>{if(!this.input)return e(null);if(this.input.constructor.elementIdentity!=="dropdown")return e(this.input);if(this.input.control)return e(this.input.control);new MutationObserver((r,o)=>{this.input.control&&(e(this.input.control),o.disconnect())}).observe(this.input,{childList:!0})})}setStates(){this.elementInternals&&this.input&&(le(this.elementInternals,"disabled",!!this.input.disabled),le(this.elementInternals,"readonly",!!this.input.readOnly),le(this.elementInternals,"required",!!this.input.required),le(this.elementInternals,"checked",!!this.input.checked))}setValidationStates(){if(this.input?.validity)for(let[e,r]of Object.entries(ce))le(this.elementInternals,r,this.input.validity[e])}};g([I],et.prototype,"labelSlot",void 0);g([I],et.prototype,"messageSlot",void 0);g([I],et.prototype,"slottedInputs",void 0);g([I],et.prototype,"input",void 0);var ho=class extends et{};ho.define(ds);var tt={modal:"modal",nonModal:"non-modal",alert:"alert"};function us(t,e="-dialog"){return t?.nodeType!==Node.ELEMENT_NODE?!1:t.tagName.toLowerCase().endsWith(e)}var ps=`${y.prefix}-dialog`;var hs=D`
  @layer base {
    :host {
      --dialog-backdrop: ${Xa};
      --dialog-starting-scale: 0.85;
    }

    ::backdrop {
      background: var(--dialog-backdrop, rgba(0, 0, 0, 0.4));
    }

    dialog {
      background: ${Q};
      border-radius: ${ti};
      border: none;
      box-shadow: ${ni};
      color: ${j};
      max-height: 100vh;
      padding: 0;
      width: 100%;
      max-width: 600px;
    }

    :host([type='non-modal']) dialog {
      inset: 0;
      z-index: 2;
      overflow: auto;
    }

    @supports (max-height: 1dvh) {
      dialog {
        max-height: 100dvh;
      }
    }
  }

  @layer animations {
    /* Disable animations for reduced motion */
    @media (prefers-reduced-motion: no-preference) {
      dialog,
      ::backdrop {
        transition: display allow-discrete, opacity, overlay allow-discrete, scale;
        transition-duration: ${pi};
        transition-timing-function: ${eo};
        /* Set opacity to 0 when closed */
        opacity: 0;
      }
      ::backdrop {
        transition-timing-function: ${hi};
      }

      /* Set opacity to 1 when open */
      [open],
      [open]::backdrop {
        opacity: 1;
      }

      /* Exit styles for dialog */
      dialog:not([open]) {
        /* Make small when leaving */
        scale: var(--dialog-starting-scale);
        /* Faster leaving the stage then entering */
        transition-timing-function: ${Zr};
      }
    }

    @starting-style {
      [open],
      [open]::backdrop {
        opacity: 0;
      }

      dialog {
        scale: var(--dialog-starting-scale);
      }
    }
  }

  @media (forced-colors: active) {
    @layer base {
      dialog {
        border: ${se} solid ${ae};
      }
    }
  }
`;var gs=C`
  <dialog
    class="dialog"
    part="dialog"
    aria-modal="${t=>t.dialogModal}"
    aria-describedby="${t=>t.dialogDescribedby}"
    aria-labelledby="${t=>t.dialogLabelledby}"
    aria-label="${t=>t.dialogLabel}"
    role="${t=>t.dialogRole}"
    @click="${(t,e)=>t.clickHandler(e.event)}"
    @cancel="${t=>t.hide()}"
    ${Le("dialog")}
  >
    <div tabindex="-1"></div>
    <slot></slot>
  </dialog>
`;var fs={name:ps,registry:y.registry,styles:hs,template:gs};var de=class extends Y{constructor(){super(...arguments),this.emitToggle=()=>{this.$emit("toggle",{oldState:this.dialog.open?"closed":"open",newState:this.dialog.open?"open":"closed"})}}get dialogDescribedby(){if(this.dialog)return this.ariaDescribedby}get dialogLabel(){if(this.dialog)return this.ariaLabel}get dialogLabelledby(){if(this.dialog)return this.ariaLabelledby}get dialogModal(){if(this.dialog&&this.type!==tt.nonModal)return!0}get dialogRole(){if(this.dialog&&this.type===tt.alert)return"alertdialog"}connectedCallback(){super.connectedCallback(),V.enqueue(()=>{this.type=this.type??tt.modal})}emitBeforeToggle(){this.$emit("beforetoggle",{oldState:this.dialog.open?"open":"closed",newState:this.dialog.open?"closed":"open"})}show(){V.enqueue(()=>{this.emitBeforeToggle(),this.type===tt.alert||this.type===tt.modal?this.dialog.showModal():this.type===tt.nonModal&&this.dialog.show(),this.querySelector("[autofocus]")?.focus?.(),this.emitToggle()})}hide(){this.emitBeforeToggle(),this.dialog.close(),this.emitToggle()}clickHandler(e){return this.dialog.open&&this.type!==tt.alert&&e.target===this.dialog&&this.hide(),!0}};g([I],de.prototype,"dialog",void 0);g([m({attribute:"aria-describedby"})],de.prototype,"ariaDescribedby",void 0);g([m({attribute:"aria-labelledby"})],de.prototype,"ariaLabelledby",void 0);g([m({attribute:"aria-label"})],de.prototype,"ariaLabel",void 0);g([m],de.prototype,"type",void 0);g([ot],de.prototype,"dialogDescribedby",null);g([ot],de.prototype,"dialogLabel",null);g([ot],de.prototype,"dialogLabelledby",null);g([ot],de.prototype,"dialogModal",null);g([ot],de.prototype,"dialogRole",null);de.define(fs);var ms=`${y.prefix}-dialog-body`;var bs=D`
  ${W("grid")}

  :host {
    background: ${Q};
    box-sizing: border-box;
    gap: ${Se};
    padding: ${Ht} ${si};
    container: dialog-body / inline-size;
  }

  .title {
    box-sizing: border-box;
    align-items: flex-start;
    background: ${Q};
    color: ${j};
    column-gap: 8px;
    display: flex;
    font-family: ${ye};
    font-size: ${Ur};
    font-weight: ${Tt};
    inset-block-start: 0;
    justify-content: space-between;
    line-height: ${oi};
    margin-block-end: calc(${Se} * -1);
    margin-block-start: calc(${Ht} * -1);
    padding-block-end: ${Se};
    padding-block-start: ${Ht};
  }

  .content {
    box-sizing: border-box;
    color: ${j};
    font-family: ${ye};
    font-size: ${ze};
    font-weight: ${he};
    line-height: ${Qe};
    min-height: 32px;
  }

  .actions {
    box-sizing: border-box;
    background: ${Q};
    display: flex;
    flex-direction: column;
    gap: ${Se};
    inset-block-end: 0;
    margin-block-end: calc(${Ht} * -1);
    padding-block-end: ${Ht};
    padding-block-start: ${Jr};
  }

  ::slotted([slot='title-action']) {
    margin-inline-start: auto;
  }

  ::slotted([slot='title']) {
    font: inherit;
    padding: 0;
    margin: 0;
  }

  /* align  title content to the end when there is no title*/
  :not(:has(:is([slot='title'], [slot='title-action']))) .title {
    justify-content: end;
  }

  @container (min-width: 480px) {
    .actions {
      align-items: center;
      flex-direction: row;
      justify-content: flex-end;
      margin-block-start: calc(${Se} * -1);
      padding-block-start: ${Se};
    }
  }

  /* For a11y, set sticky position for title and actions when the viewport is tall enough */
  @media (min-height: 480px) {
    .title {
      position: sticky;
      z-index: 1;
    }
    .actions {
      position: sticky;
      z-index: 2;
    }
  }
`;var vs=C`
  <template>
    <div class="title" part="title">
      <slot name="title"></slot>
      <slot name="title-action"></slot>
      <slot name="close" @click="${(t,e)=>t.clickHandler(e.event)}"></slot>
    </div>
    <div class="content" part="content"><slot></slot></div>
    <div class="actions" part="actions"><slot name="action"></slot></div>
  </template>
`;var ks={name:ms,registry:y.registry,styles:bs,template:vs};var go=class extends Y{clickHandler(e){if(!e.defaultPrevented){let r=this.parentElement;us(r)&&r.hide()}return!0}};go.define(ks);var $c="adoptedStyleSheets"in document,Tc="CSSScopeRule"in window,xs=new WeakMap,ys=new Map,gr=new WeakMap,mn=new WeakMap,hr=new CSSStyleSheet;function vn(t,e=document){if(!(!e||!Oc(e))){if(!$c||e instanceof HTMLElement&&!e.shadowRoot&&!Tc){let r=e===document?document.documentElement:e;Mc(t,r);return}[document,document.documentElement,document.body].includes(e)?Lc(t):Rc(t,e)}}var Ac=/^[a-zA-Z_-][a-zA-Z0-9_-]*$/;function Cc(t){return Ac.test(t)?t:""}var Hc=/(;|{|}|\/\*|\*\/|@import|url\s*\(|expression\s*\(|javascript:)/i;function Ic(t){return Hc.test(t)?"":t}function bn(t){let e=xs.get(t);return e===void 0&&(e=Object.keys(t).reduce((r,o)=>{let n=Cc(o),a=Ic(t[o].toString());return n&&a?`${r}--${n}:${a};`:r},""),xs.set(t,e)),e}function Oc(t){return[document,document.documentElement].includes(t)||t instanceof HTMLElement&&!!t.closest("body")}function Lc(t){if(t===null){document.adoptedStyleSheets.includes(hr)&&hr.replaceSync("");return}hr.replaceSync(`
    html {
      ${bn(t)}
    }
  `),document.adoptedStyleSheets.includes(hr)||document.adoptedStyleSheets.push(hr)}function Rc(t,e){if(t===null){e.shadowRoot&&gr.has(e)?gr.get(e).replaceSync(""):(delete e.dataset.fluentTheme,Ss(e));return}e.shadowRoot?Dc(e).replaceSync(`
      :host {
        ${bn(t)}
      }
    `):(e.dataset.fluentTheme=Ec(bn(t)),Ss(e))}function Dc(t){if(!gr.has(t)){let e=new CSSStyleSheet;gr.set(t,e),t.shadowRoot?.adoptedStyleSheets.push(e)}return gr.get(t)}function Ec(t){let e=ys.get(t);if(e===void 0){e=pr("fluent-theme-");let r=new CSSStyleSheet;ys.set(t,e),r.replaceSync(`
      @scope ([data-fluent-theme="${e}"]) {
        :scope {
          ${t}
        }
      }
    `),document.adoptedStyleSheets.push(r)}return e}function Mc(t,e){let r;if(t===null){if(!mn.has(e))return;r=mn.get(e)}else mn.set(e,t),r=t;for(let[o,n]of Object.entries(r))t===null?e.style.removeProperty(`--${o}`):e.style.setProperty(`--${o}`,n.toString())}var{userAgent:_c}=navigator,zc=/\bAppleWebKit\/[\d+\.]+\b/.test(_c);function Ss(t){if(!zc)return;let e="visibility",r="hidden",o=t.style.getPropertyValue(e);t.style.setProperty(e,r),V.process(),t.style.setProperty(e,o)}var s={2:"#050505",4:"#0a0a0a",6:"#0f0f0f",8:"#141414",10:"#1a1a1a",12:"#1f1f1f",14:"#242424",16:"#292929",18:"#2e2e2e",20:"#333333",22:"#383838",24:"#3d3d3d",26:"#424242",28:"#474747",30:"#4d4d4d",32:"#525252",34:"#575757",36:"#5c5c5c",38:"#616161",40:"#666666",42:"#6b6b6b",44:"#707070",46:"#757575",48:"#7a7a7a",50:"#808080",52:"#858585",54:"#8a8a8a",56:"#8f8f8f",58:"#949494",60:"#999999",62:"#9e9e9e",64:"#a3a3a3",66:"#a8a8a8",68:"#adadad",70:"#b3b3b3",72:"#b8b8b8",74:"#bdbdbd",76:"#c2c2c2",78:"#c7c7c7",80:"#cccccc",82:"#d1d1d1",84:"#d6d6d6",86:"#dbdbdb",88:"#e0e0e0",90:"#e6e6e6",92:"#ebebeb",94:"#f0f0f0",96:"#f5f5f5",98:"#fafafa",99:"#fcfcfc"},z={5:"rgba(255, 255, 255, 0.05)",10:"rgba(255, 255, 255, 0.1)",20:"rgba(255, 255, 255, 0.2)",30:"rgba(255, 255, 255, 0.3)",40:"rgba(255, 255, 255, 0.4)",50:"rgba(255, 255, 255, 0.5)",60:"rgba(255, 255, 255, 0.6)",70:"rgba(255, 255, 255, 0.7)",80:"rgba(255, 255, 255, 0.8)",90:"rgba(255, 255, 255, 0.9)"},ue={5:"rgba(0, 0, 0, 0.05)",10:"rgba(0, 0, 0, 0.1)",20:"rgba(0, 0, 0, 0.2)",30:"rgba(0, 0, 0, 0.3)",40:"rgba(0, 0, 0, 0.4)",50:"rgba(0, 0, 0, 0.5)",60:"rgba(0, 0, 0, 0.6)",70:"rgba(0, 0, 0, 0.7)",80:"rgba(0, 0, 0, 0.8)",90:"rgba(0, 0, 0, 0.9)"},Bs={5:"rgba(26, 26, 26, 0.05)",10:"rgba(26, 26, 26, 0.1)",20:"rgba(26, 26, 26, 0.2)",30:"rgba(26, 26, 26, 0.3)",40:"rgba(26, 26, 26, 0.4)",50:"rgba(26, 26, 26, 0.5)",60:"rgba(26, 26, 26, 0.6)",70:"rgba(26, 26, 26, 0.7)",80:"rgba(26, 26, 26, 0.8)",90:"rgba(26, 26, 26, 0.9)"},Ns={5:"rgba(31, 31, 31, 0.05)",10:"rgba(31, 31, 31, 0.1)",20:"rgba(31, 31, 31, 0.2)",30:"rgba(31, 31, 31, 0.3)",40:"rgba(31, 31, 31, 0.4)",50:"rgba(31, 31, 31, 0.5)",60:"rgba(31, 31, 31, 0.6)",70:"rgba(31, 31, 31, 0.7)",80:"rgba(31, 31, 31, 0.8)",90:"rgba(31, 31, 31, 0.9)"},kn={5:"rgba(36, 36, 36, 0.05)",10:"rgba(36, 36, 36, 0.1)",20:"rgba(36, 36, 36, 0.2)",30:"rgba(36, 36, 36, 0.3)",40:"rgba(36, 36, 36, 0.4)",50:"rgba(36, 36, 36, 0.5)",60:"rgba(36, 36, 36, 0.6)",70:"rgba(36, 36, 36, 0.7)",80:"rgba(36, 36, 36, 0.8)",90:"rgba(36, 36, 36, 0.9)"},b="#ffffff",Mt="#000000";var Ps={shade50:"#130204",shade40:"#230308",shade30:"#420610",shade20:"#590815",shade10:"#690a19",primary:"#750b1c",tint10:"#861b2c",tint20:"#962f3f",tint30:"#ac4f5e",tint40:"#d69ca5",tint50:"#e9c7cd",tint60:"#f9f0f2"};var xn={shade50:"#200205",shade40:"#3b0509",shade30:"#6e0811",shade20:"#960b18",shade10:"#b10e1c",primary:"#c50f1f",tint10:"#cc2635",tint20:"#d33f4c",tint30:"#dc626d",tint40:"#eeacb2",tint50:"#f6d1d5",tint60:"#fdf3f4"},ws={shade50:"#210809",shade40:"#3f1011",shade30:"#751d1f",shade20:"#9f282b",shade10:"#bc2f32",primary:"#d13438",tint10:"#d7494c",tint20:"#dc5e62",tint30:"#e37d80",tint40:"#f1bbbc",tint50:"#f8dadb",tint60:"#fdf6f6"},Fs={shade50:"#230900",shade40:"#411200",shade30:"#7a2101",shade20:"#a62d01",shade10:"#c43501",primary:"#da3b01",tint10:"#de501c",tint20:"#e36537",tint30:"#e9835e",tint40:"#f4bfab",tint50:"#f9dcd1",tint60:"#fdf6f3"};var $s={shade50:"#200d03",shade40:"#3d1805",shade30:"#712d09",shade20:"#9a3d0c",shade10:"#b6480e",primary:"#ca5010",tint10:"#d06228",tint20:"#d77440",tint30:"#df8e64",tint40:"#efc4ad",tint50:"#f7dfd2",tint60:"#fdf7f4"},Ts={shade50:"#271002",shade40:"#4a1e04",shade30:"#8a3707",shade20:"#bc4b09",shade10:"#de590b",primary:"#f7630c",tint10:"#f87528",tint20:"#f98845",tint30:"#faa06b",tint40:"#fdcfb4",tint50:"#fee5d7",tint60:"#fff9f5"},As={shade50:"#291600",shade40:"#4d2a00",shade30:"#8f4e00",shade20:"#c26a00",shade10:"#e67e00",primary:"#ff8c00",tint10:"#ff9a1f",tint20:"#ffa83d",tint30:"#ffba66",tint40:"#ffddb3",tint50:"#ffedd6",tint60:"#fffaf5"},Cs={shade50:"#251a00",shade40:"#463100",shade30:"#835b00",shade20:"#b27c00",shade10:"#d39300",primary:"#eaa300",tint10:"#edad1c",tint20:"#efb839",tint30:"#f2c661",tint40:"#f9e2ae",tint50:"#fcefd3",tint60:"#fefbf4"},Hs={shade50:"#282400",shade40:"#4c4400",shade30:"#817400",shade20:"#c0ad00",shade10:"#e4cc00",primary:"#fde300",tint10:"#fde61e",tint20:"#fdea3d",tint30:"#feee66",tint40:"#fef7b2",tint50:"#fffad6",tint60:"#fffef5"},Is={shade50:"#1f1900",shade40:"#3a2f00",shade30:"#6c5700",shade20:"#937700",shade10:"#ae8c00",primary:"#c19c00",tint10:"#c8a718",tint20:"#d0b232",tint30:"#dac157",tint40:"#ecdfa5",tint50:"#f5eece",tint60:"#fdfbf2"},Os={shade50:"#181202",shade40:"#2e2103",shade30:"#553e06",shade20:"#745408",shade10:"#89640a",primary:"#986f0b",tint10:"#a47d1e",tint20:"#b18c34",tint30:"#c1a256",tint40:"#e0cea2",tint50:"#efe4cb",tint60:"#fbf8f2"},Ls={shade50:"#170e07",shade40:"#2b1a0e",shade30:"#50301a",shade20:"#6c4123",shade10:"#804d29",primary:"#8e562e",tint10:"#9c663f",tint20:"#a97652",tint30:"#bb8f6f",tint40:"#ddc3b0",tint50:"#edded3",tint60:"#faf7f4"};var Rs={shade50:"#0c1501",shade40:"#162702",shade30:"#294903",shade20:"#376304",shade10:"#427505",primary:"#498205",tint10:"#599116",tint20:"#6ba02b",tint30:"#85b44c",tint40:"#bdd99b",tint50:"#dbebc7",tint60:"#f6faf0"},Ds={shade50:"#002111",shade40:"#003d20",shade30:"#00723b",shade20:"#009b51",shade10:"#00b85f",primary:"#00cc6a",tint10:"#19d279",tint20:"#34d889",tint30:"#5ae0a0",tint40:"#a8f0cd",tint50:"#cff7e4",tint60:"#f3fdf8"},Es={shade50:"#031a02",shade40:"#063004",shade30:"#0b5a08",shade20:"#0e7a0b",shade10:"#11910d",primary:"#13a10e",tint10:"#27ac22",tint20:"#3db838",tint30:"#5ec75a",tint40:"#a7e3a5",tint50:"#cef0cd",tint60:"#f2fbf2"},yn={shade50:"#031403",shade40:"#052505",shade30:"#094509",shade20:"#0c5e0c",shade10:"#0e700e",primary:"#107c10",tint10:"#218c21",tint20:"#359b35",tint30:"#54b054",tint40:"#9fd89f",tint50:"#c9eac9",tint60:"#f1faf1"},Ms={shade50:"#021102",shade40:"#032003",shade30:"#063b06",shade20:"#085108",shade10:"#0a5f0a",primary:"#0b6a0b",tint10:"#1a7c1a",tint20:"#2d8e2d",tint30:"#4da64d",tint40:"#9ad29a",tint50:"#c6e7c6",tint60:"#f0f9f0"},_s={shade50:"#001d1f",shade40:"#00373a",shade30:"#00666d",shade20:"#008b94",shade10:"#00a5af",primary:"#00b7c3",tint10:"#18bfca",tint20:"#32c8d1",tint30:"#58d3db",tint40:"#a6e9ed",tint50:"#cef3f5",tint60:"#f2fcfd"},zs={shade50:"#001516",shade40:"#012728",shade30:"#02494c",shade20:"#026467",shade10:"#037679",primary:"#038387",tint10:"#159195",tint20:"#2aa0a4",tint30:"#4cb4b7",tint40:"#9bd9db",tint50:"#c7ebec",tint60:"#f0fafa"};var Vs={shade50:"#000f12",shade40:"#001b22",shade30:"#00333f",shade20:"#004555",shade10:"#005265",primary:"#005b70",tint10:"#0f6c81",tint20:"#237d92",tint30:"#4496a9",tint40:"#94c8d4",tint50:"#c3e1e8",tint60:"#eff7f9"};var js={shade50:"#001322",shade40:"#002440",shade30:"#004377",shade20:"#005ba1",shade10:"#006cbf",primary:"#0078d4",tint10:"#1a86d9",tint20:"#3595de",tint30:"#5caae5",tint40:"#a9d3f2",tint50:"#d0e7f8",tint60:"#f3f9fd"},Ws={shade50:"#000c16",shade40:"#00172a",shade30:"#002c4e",shade20:"#003b6a",shade10:"#00467e",primary:"#004e8c",tint10:"#125e9a",tint20:"#286fa8",tint30:"#4a89ba",tint40:"#9abfdc",tint50:"#c7dced",tint60:"#f0f6fa"};var Gs={shade50:"#0d1126",shade40:"#182047",shade30:"#2c3c85",shade20:"#3c51b4",shade10:"#4760d5",primary:"#4f6bed",tint10:"#637cef",tint20:"#778df1",tint30:"#93a4f4",tint40:"#c8d1fa",tint50:"#e1e6fc",tint60:"#f7f9fe"},Xs={shade50:"#00061d",shade40:"#000c36",shade30:"#001665",shade20:"#001e89",shade10:"#0023a2",primary:"#0027b4",tint10:"#173bbd",tint20:"#3050c6",tint30:"#546fd2",tint40:"#a3b2e8",tint50:"#ccd5f3",tint60:"#f2f4fc"},Us={shade50:"#120f25",shade40:"#221d46",shade30:"#3f3682",shade20:"#5649b0",shade10:"#6656d1",primary:"#7160e8",tint10:"#8172eb",tint20:"#9184ee",tint30:"#a79cf1",tint40:"#d2ccf8",tint50:"#e7e4fb",tint60:"#f9f8fe"},qs={shade50:"#0f0717",shade40:"#1c0e2b",shade30:"#341a51",shade20:"#46236e",shade10:"#532982",primary:"#5c2e91",tint10:"#6b3f9e",tint20:"#7c52ab",tint30:"#9470bd",tint40:"#c6b1de",tint50:"#e0d3ed",tint60:"#f7f4fb"};var Ks={shade50:"#160418",shade40:"#29072e",shade30:"#4c0d55",shade20:"#671174",shade10:"#7a1589",primary:"#881798",tint10:"#952aa4",tint20:"#a33fb1",tint30:"#b55fc1",tint40:"#d9a7e0",tint50:"#eaceef",tint60:"#faf2fb"},Ys={shade50:"#1f091d",shade40:"#3a1136",shade30:"#6d2064",shade20:"#932b88",shade10:"#af33a1",primary:"#c239b3",tint10:"#c94cbc",tint20:"#d161c4",tint30:"#da7ed0",tint40:"#edbbe7",tint50:"#f5daf2",tint60:"#fdf5fc"},Js={shade50:"#1c0b1f",shade40:"#35153a",shade30:"#63276d",shade20:"#863593",shade10:"#9f3faf",primary:"#b146c2",tint10:"#ba58c9",tint20:"#c36bd1",tint30:"#cf87da",tint40:"#e6bfed",tint50:"#f2dcf5",tint60:"#fcf6fd"},Qs={shade50:"#24091b",shade40:"#441232",shade30:"#80215d",shade20:"#ad2d7e",shade10:"#cd3595",primary:"#e43ba6",tint10:"#e750b0",tint20:"#ea66ba",tint30:"#ef85c8",tint40:"#f7c0e3",tint50:"#fbddf0",tint60:"#fef6fb"};var Zs={shade50:"#1f0013",shade40:"#390024",shade30:"#6b0043",shade20:"#91005a",shade10:"#ac006b",primary:"#bf0077",tint10:"#c71885",tint20:"#ce3293",tint30:"#d957a8",tint40:"#eca5d1",tint50:"#f5cee6",tint60:"#fcf2f9"},el={shade50:"#13000c",shade40:"#240017",shade30:"#43002b",shade20:"#5a003b",shade10:"#6b0045",primary:"#77004d",tint10:"#87105d",tint20:"#98246f",tint30:"#ad4589",tint40:"#d696c0",tint50:"#e9c4dc",tint60:"#faf0f6"},tl={shade50:"#141313",shade40:"#252323",shade30:"#444241",shade20:"#5d5958",shade10:"#6e6968",primary:"#7a7574",tint10:"#8a8584",tint20:"#9a9594",tint30:"#afabaa",tint40:"#d7d4d4",tint50:"#eae8e8",tint60:"#faf9f9"},rl={shade50:"#0f0e0e",shade40:"#1c1b1a",shade30:"#343231",shade20:"#474443",shade10:"#54514f",primary:"#5d5a58",tint10:"#706d6b",tint20:"#84817e",tint30:"#9e9b99",tint40:"#cecccb",tint50:"#e5e4e3",tint60:"#f8f8f8"};var ol={shade50:"#111314",shade40:"#1f2426",shade30:"#3b4447",shade20:"#505c60",shade10:"#5f6d71",primary:"#69797e",tint10:"#79898d",tint20:"#89989d",tint30:"#a0adb2",tint40:"#cdd6d8",tint50:"#e4e9ea",tint60:"#f8f9fa"},nl={shade50:"#090a0b",shade40:"#111315",shade30:"#202427",shade20:"#2b3135",shade10:"#333a3f",primary:"#394146",tint10:"#4d565c",tint20:"#626c72",tint30:"#808a90",tint40:"#bcc3c7",tint50:"#dbdfe1",tint60:"#f6f7f8"};var B={red:ws,green:yn,darkOrange:Fs,yellow:Hs,berry:Ys,lightGreen:Es,marigold:Cs},Te={darkRed:Ps,cranberry:xn,pumpkin:$s,peach:As,gold:Is,brass:Os,brown:Ls,forest:Rs,seafoam:Ds,darkGreen:Ms,lightTeal:_s,teal:zs,steel:Vs,blue:js,royalBlue:Ws,cornflower:Gs,navy:Xs,lavender:Us,purple:qs,grape:Ks,lilac:Js,pink:Qs,magenta:Zs,plum:el,beige:tl,mink:rl,platinum:ol,anchor:nl},S={cranberry:xn,green:yn,orange:Ts};var fo=["red","green","darkOrange","yellow","berry","lightGreen","marigold"],mo=["darkRed","cranberry","pumpkin","peach","gold","brass","brown","forest","seafoam","darkGreen","lightTeal","teal","steel","blue","royalBlue","cornflower","navy","lavender","purple","grape","lilac","pink","magenta","plum","beige","mink","platinum","anchor"];var U={success:"green",warning:"orange",danger:"cranberry"};var fr=fo.reduce((t,e)=>{let r=e.slice(0,1).toUpperCase()+e.slice(1),o={[`colorPalette${r}Background1`]:B[e].tint60,[`colorPalette${r}Background2`]:B[e].tint40,[`colorPalette${r}Background3`]:B[e].primary,[`colorPalette${r}Foreground1`]:B[e].shade10,[`colorPalette${r}Foreground2`]:B[e].shade30,[`colorPalette${r}Foreground3`]:B[e].primary,[`colorPalette${r}BorderActive`]:B[e].primary,[`colorPalette${r}Border1`]:B[e].tint40,[`colorPalette${r}Border2`]:B[e].primary};return Object.assign(t,o)},{});fr.colorPaletteYellowForeground1=B.yellow.shade30;fr.colorPaletteRedForegroundInverted=B.red.tint20;fr.colorPaletteGreenForegroundInverted=B.green.tint20;fr.colorPaletteYellowForegroundInverted=B.yellow.tint40;var Vc=mo.reduce((t,e)=>{let r=e.slice(0,1).toUpperCase()+e.slice(1),o={[`colorPalette${r}Background2`]:Te[e].tint40,[`colorPalette${r}Foreground2`]:Te[e].shade30,[`colorPalette${r}BorderActive`]:Te[e].primary};return Object.assign(t,o)},{}),al={...fr,...Vc},kt=Object.entries(U).reduce((t,[e,r])=>{let o=e.slice(0,1).toUpperCase()+e.slice(1),n={[`colorStatus${o}Background1`]:S[r].tint60,[`colorStatus${o}Background2`]:S[r].tint40,[`colorStatus${o}Background3`]:S[r].primary,[`colorStatus${o}Foreground1`]:S[r].shade10,[`colorStatus${o}Foreground2`]:S[r].shade30,[`colorStatus${o}Foreground3`]:S[r].primary,[`colorStatus${o}ForegroundInverted`]:S[r].tint30,[`colorStatus${o}BorderActive`]:S[r].primary,[`colorStatus${o}Border1`]:S[r].tint40,[`colorStatus${o}Border2`]:S[r].primary};return Object.assign(t,n)},{});kt.colorStatusDangerBackground3Hover=S[U.danger].shade10;kt.colorStatusDangerBackground3Pressed=S[U.danger].shade20;kt.colorStatusWarningForeground1=S[U.warning].shade20;kt.colorStatusWarningForeground3=S[U.warning].shade20;kt.colorStatusWarningBorder2=S[U.warning].shade20;var il=t=>({colorNeutralForeground1:s[14],colorNeutralForeground1Hover:s[14],colorNeutralForeground1Pressed:s[14],colorNeutralForeground1Selected:s[14],colorNeutralForeground2:s[26],colorNeutralForeground2Hover:s[14],colorNeutralForeground2Pressed:s[14],colorNeutralForeground2Selected:s[14],colorNeutralForeground2BrandHover:t[80],colorNeutralForeground2BrandPressed:t[70],colorNeutralForeground2BrandSelected:t[80],colorNeutralForeground3:s[38],colorNeutralForeground3Hover:s[26],colorNeutralForeground3Pressed:s[26],colorNeutralForeground3Selected:s[26],colorNeutralForeground3BrandHover:t[80],colorNeutralForeground3BrandPressed:t[70],colorNeutralForeground3BrandSelected:t[80],colorNeutralForeground4:s[44],colorNeutralForeground5:s[38],colorNeutralForeground5Hover:s[14],colorNeutralForeground5Pressed:s[14],colorNeutralForeground5Selected:s[14],colorNeutralForegroundDisabled:s[74],colorNeutralForegroundInvertedDisabled:z[40],colorBrandForegroundLink:t[70],colorBrandForegroundLinkHover:t[60],colorBrandForegroundLinkPressed:t[40],colorBrandForegroundLinkSelected:t[70],colorNeutralForeground2Link:s[26],colorNeutralForeground2LinkHover:s[14],colorNeutralForeground2LinkPressed:s[14],colorNeutralForeground2LinkSelected:s[14],colorCompoundBrandForeground1:t[80],colorCompoundBrandForeground1Hover:t[70],colorCompoundBrandForeground1Pressed:t[60],colorBrandForeground1:t[80],colorBrandForeground2:t[70],colorBrandForeground2Hover:t[60],colorBrandForeground2Pressed:t[30],colorNeutralForeground1Static:s[14],colorNeutralForegroundStaticInverted:b,colorNeutralForegroundInverted:b,colorNeutralForegroundInvertedHover:b,colorNeutralForegroundInvertedPressed:b,colorNeutralForegroundInvertedSelected:b,colorNeutralForegroundInverted2:b,colorNeutralForegroundOnBrand:b,colorNeutralForegroundInvertedLink:b,colorNeutralForegroundInvertedLinkHover:b,colorNeutralForegroundInvertedLinkPressed:b,colorNeutralForegroundInvertedLinkSelected:b,colorBrandForegroundInverted:t[100],colorBrandForegroundInvertedHover:t[110],colorBrandForegroundInvertedPressed:t[100],colorBrandForegroundOnLight:t[80],colorBrandForegroundOnLightHover:t[70],colorBrandForegroundOnLightPressed:t[50],colorBrandForegroundOnLightSelected:t[60],colorNeutralBackground1:b,colorNeutralBackground1Hover:s[96],colorNeutralBackground1Pressed:s[88],colorNeutralBackground1Selected:s[92],colorNeutralBackground2:s[98],colorNeutralBackground2Hover:s[94],colorNeutralBackground2Pressed:s[86],colorNeutralBackground2Selected:s[90],colorNeutralBackground3:s[96],colorNeutralBackground3Hover:s[92],colorNeutralBackground3Pressed:s[84],colorNeutralBackground3Selected:s[88],colorNeutralBackground4:s[94],colorNeutralBackground4Hover:s[98],colorNeutralBackground4Pressed:s[96],colorNeutralBackground4Selected:b,colorNeutralBackground5:s[92],colorNeutralBackground5Hover:s[96],colorNeutralBackground5Pressed:s[94],colorNeutralBackground5Selected:s[98],colorNeutralBackground6:s[90],colorNeutralBackground7:"#00000000",colorNeutralBackground7Hover:s[92],colorNeutralBackground7Pressed:s[84],colorNeutralBackground7Selected:"#00000000",colorNeutralBackground8:s[99],colorNeutralBackgroundInverted:s[16],colorNeutralBackgroundInvertedHover:s[24],colorNeutralBackgroundInvertedPressed:s[12],colorNeutralBackgroundInvertedSelected:s[22],colorNeutralBackgroundStatic:s[20],colorNeutralBackgroundAlpha:z[50],colorNeutralBackgroundAlpha2:z[80],colorSubtleBackground:"transparent",colorSubtleBackgroundHover:s[96],colorSubtleBackgroundPressed:s[88],colorSubtleBackgroundSelected:s[92],colorSubtleBackgroundLightAlphaHover:z[70],colorSubtleBackgroundLightAlphaPressed:z[50],colorSubtleBackgroundLightAlphaSelected:"transparent",colorSubtleBackgroundInverted:"transparent",colorSubtleBackgroundInvertedHover:ue[10],colorSubtleBackgroundInvertedPressed:ue[30],colorSubtleBackgroundInvertedSelected:ue[20],colorTransparentBackground:"transparent",colorTransparentBackgroundHover:"transparent",colorTransparentBackgroundPressed:"transparent",colorTransparentBackgroundSelected:"transparent",colorNeutralBackgroundDisabled:s[94],colorNeutralBackgroundDisabled2:b,colorNeutralBackgroundInvertedDisabled:z[10],colorNeutralStencil1:s[90],colorNeutralStencil2:s[98],colorNeutralStencil1Alpha:ue[10],colorNeutralStencil2Alpha:ue[5],colorBackgroundOverlay:ue[40],colorScrollbarOverlay:ue[50],colorBrandBackground:t[80],colorBrandBackgroundHover:t[70],colorBrandBackgroundPressed:t[40],colorBrandBackgroundSelected:t[60],colorCompoundBrandBackground:t[80],colorCompoundBrandBackgroundHover:t[70],colorCompoundBrandBackgroundPressed:t[60],colorBrandBackgroundStatic:t[80],colorBrandBackground2:t[160],colorBrandBackground2Hover:t[150],colorBrandBackground2Pressed:t[130],colorBrandBackground3Static:t[60],colorBrandBackground4Static:t[40],colorBrandBackgroundInverted:b,colorBrandBackgroundInvertedHover:t[160],colorBrandBackgroundInvertedPressed:t[140],colorBrandBackgroundInvertedSelected:t[150],colorNeutralCardBackground:s[98],colorNeutralCardBackgroundHover:b,colorNeutralCardBackgroundPressed:s[96],colorNeutralCardBackgroundSelected:s[92],colorNeutralCardBackgroundDisabled:s[94],colorNeutralStrokeAccessible:s[38],colorNeutralStrokeAccessibleHover:s[34],colorNeutralStrokeAccessiblePressed:s[30],colorNeutralStrokeAccessibleSelected:t[80],colorNeutralStroke1:s[82],colorNeutralStroke1Hover:s[78],colorNeutralStroke1Pressed:s[70],colorNeutralStroke1Selected:s[74],colorNeutralStroke2:s[88],colorNeutralStroke3:s[94],colorNeutralStroke4:s[92],colorNeutralStroke4Hover:s[88],colorNeutralStroke4Pressed:s[84],colorNeutralStroke4Selected:s[92],colorNeutralStrokeSubtle:s[88],colorNeutralStrokeOnBrand:b,colorNeutralStrokeOnBrand2:b,colorNeutralStrokeOnBrand2Hover:b,colorNeutralStrokeOnBrand2Pressed:b,colorNeutralStrokeOnBrand2Selected:b,colorBrandStroke1:t[80],colorBrandStroke2:t[140],colorBrandStroke2Hover:t[120],colorBrandStroke2Pressed:t[80],colorBrandStroke2Contrast:t[140],colorCompoundBrandStroke:t[80],colorCompoundBrandStrokeHover:t[70],colorCompoundBrandStrokePressed:t[60],colorNeutralStrokeDisabled:s[88],colorNeutralStrokeDisabled2:s[92],colorNeutralStrokeInvertedDisabled:z[40],colorTransparentStroke:"transparent",colorTransparentStrokeInteractive:"transparent",colorTransparentStrokeDisabled:"transparent",colorNeutralStrokeAlpha:ue[5],colorNeutralStrokeAlpha2:z[20],colorStrokeFocus1:b,colorStrokeFocus2:Mt,colorNeutralShadowAmbient:"rgba(0,0,0,0.12)",colorNeutralShadowKey:"rgba(0,0,0,0.14)",colorNeutralShadowAmbientLighter:"rgba(0,0,0,0.06)",colorNeutralShadowKeyLighter:"rgba(0,0,0,0.07)",colorNeutralShadowAmbientDarker:"rgba(0,0,0,0.20)",colorNeutralShadowKeyDarker:"rgba(0,0,0,0.24)",colorBrandShadowAmbient:"rgba(0,0,0,0.30)",colorBrandShadowKey:"rgba(0,0,0,0.25)"});var mr={borderRadiusNone:"0",borderRadiusSmall:"2px",borderRadiusMedium:"4px",borderRadiusLarge:"6px",borderRadiusXLarge:"8px",borderRadius2XLarge:"12px",borderRadius3XLarge:"16px",borderRadius4XLarge:"24px",borderRadius5XLarge:"32px",borderRadius6XLarge:"40px",borderRadiusCircular:"10000px"};var bo={curveAccelerateMax:"cubic-bezier(0.9,0.1,1,0.2)",curveAccelerateMid:"cubic-bezier(1,0,1,1)",curveAccelerateMin:"cubic-bezier(0.8,0,0.78,1)",curveDecelerateMax:"cubic-bezier(0.1,0.9,0.2,1)",curveDecelerateMid:"cubic-bezier(0,0,0,1)",curveDecelerateMin:"cubic-bezier(0.33,0,0.1,1)",curveEasyEaseMax:"cubic-bezier(0.8,0,0.2,1)",curveEasyEase:"cubic-bezier(0.33,0,0.67,1)",curveLinear:"cubic-bezier(0,0,1,1)"};var vo={durationUltraFast:"50ms",durationFaster:"100ms",durationFast:"150ms",durationNormal:"200ms",durationGentle:"250ms",durationSlow:"300ms",durationSlower:"400ms",durationUltraSlow:"500ms"};var br={fontSizeBase100:"10px",fontSizeBase200:"12px",fontSizeBase300:"14px",fontSizeBase400:"16px",fontSizeBase500:"20px",fontSizeBase600:"24px",fontSizeHero700:"28px",fontSizeHero800:"32px",fontSizeHero900:"40px",fontSizeHero1000:"68px"},vr={lineHeightBase100:"14px",lineHeightBase200:"16px",lineHeightBase300:"20px",lineHeightBase400:"22px",lineHeightBase500:"28px",lineHeightBase600:"32px",lineHeightHero700:"36px",lineHeightHero800:"40px",lineHeightHero900:"52px",lineHeightHero1000:"92px"},kr={fontWeightRegular:400,fontWeightMedium:500,fontWeightSemibold:600,fontWeightBold:700},xr={fontFamilyBase:"'Segoe UI', 'Segoe UI Web (West European)', -apple-system, BlinkMacSystemFont, Roboto, 'Helvetica Neue', sans-serif",fontFamilyMonospace:"Consolas, 'Courier New', Courier, monospace",fontFamilyNumeric:"Bahnschrift, 'Segoe UI', 'Segoe UI Web (West European)', -apple-system, BlinkMacSystemFont, Roboto, 'Helvetica Neue', sans-serif"};var O={none:"0",xxs:"2px",xs:"4px",sNudge:"6px",s:"8px",mNudge:"10px",m:"12px",l:"16px",xl:"20px",xxl:"24px",xxxl:"32px"},ko={spacingHorizontalNone:O.none,spacingHorizontalXXS:O.xxs,spacingHorizontalXS:O.xs,spacingHorizontalSNudge:O.sNudge,spacingHorizontalS:O.s,spacingHorizontalMNudge:O.mNudge,spacingHorizontalM:O.m,spacingHorizontalL:O.l,spacingHorizontalXL:O.xl,spacingHorizontalXXL:O.xxl,spacingHorizontalXXXL:O.xxxl},xo={spacingVerticalNone:O.none,spacingVerticalXXS:O.xxs,spacingVerticalXS:O.xs,spacingVerticalSNudge:O.sNudge,spacingVerticalS:O.s,spacingVerticalMNudge:O.mNudge,spacingVerticalM:O.m,spacingVerticalL:O.l,spacingVerticalXL:O.xl,spacingVerticalXXL:O.xxl,spacingVerticalXXXL:O.xxxl};var yr={strokeWidthThin:"1px",strokeWidthThick:"2px",strokeWidthThicker:"3px",strokeWidthThickest:"4px"};function _t(t,e,r=""){return{[`shadow2${r}`]:`0 0 2px ${t}, 0 1px 2px ${e}`,[`shadow4${r}`]:`0 0 2px ${t}, 0 2px 4px ${e}`,[`shadow8${r}`]:`0 0 2px ${t}, 0 4px 8px ${e}`,[`shadow16${r}`]:`0 0 2px ${t}, 0 8px 16px ${e}`,[`shadow28${r}`]:`0 0 8px ${t}, 0 14px 28px ${e}`,[`shadow64${r}`]:`0 0 8px ${t}, 0 32px 64px ${e}`}}var sl=t=>{let e=il(t);return{...mr,...br,...vr,...xr,...kr,...yr,...ko,...xo,...vo,...bo,...e,...al,...kt,..._t(e.colorNeutralShadowAmbient,e.colorNeutralShadowKey),..._t(e.colorBrandShadowAmbient,e.colorBrandShadowKey,"Brand")}};var yo={10:"#061724",20:"#082338",30:"#0a2e4a",40:"#0c3b5e",50:"#0e4775",60:"#0f548c",70:"#115ea3",80:"#0f6cbd",90:"#2886de",100:"#479ef5",110:"#62abf5",120:"#77b7f7",130:"#96c6fa",140:"#b4d6fa",150:"#cfe4fa",160:"#ebf3fc"};var Ae=fo.reduce((t,e)=>{let r=e.slice(0,1).toUpperCase()+e.slice(1),o={[`colorPalette${r}Background1`]:B[e].shade40,[`colorPalette${r}Background2`]:B[e].shade30,[`colorPalette${r}Background3`]:B[e].primary,[`colorPalette${r}Foreground1`]:B[e].tint30,[`colorPalette${r}Foreground2`]:B[e].tint40,[`colorPalette${r}Foreground3`]:B[e].tint20,[`colorPalette${r}BorderActive`]:B[e].tint30,[`colorPalette${r}Border1`]:B[e].primary,[`colorPalette${r}Border2`]:B[e].tint20};return Object.assign(t,o)},{});Ae.colorPaletteRedForeground3=B.red.tint30;Ae.colorPaletteRedBorder2=B.red.tint30;Ae.colorPaletteGreenForeground3=B.green.tint40;Ae.colorPaletteGreenBorder2=B.green.tint40;Ae.colorPaletteDarkOrangeForeground3=B.darkOrange.tint30;Ae.colorPaletteDarkOrangeBorder2=B.darkOrange.tint30;Ae.colorPaletteRedForegroundInverted=B.red.primary;Ae.colorPaletteGreenForegroundInverted=B.green.primary;Ae.colorPaletteYellowForegroundInverted=B.yellow.shade30;var Sn=mo.reduce((t,e)=>{let r=e.slice(0,1).toUpperCase()+e.slice(1),o={[`colorPalette${r}Background2`]:Te[e].shade30,[`colorPalette${r}Foreground2`]:Te[e].tint40,[`colorPalette${r}BorderActive`]:Te[e].tint30};return Object.assign(t,o)},{});Sn.colorPaletteDarkRedBackground2=Te.darkRed.shade20;Sn.colorPalettePlumBackground2=Te.plum.shade20;var ll={...Ae,...Sn},Ge=Object.entries(U).reduce((t,[e,r])=>{let o=e.slice(0,1).toUpperCase()+e.slice(1),n={[`colorStatus${o}Background1`]:S[r].shade40,[`colorStatus${o}Background2`]:S[r].shade30,[`colorStatus${o}Background3`]:S[r].primary,[`colorStatus${o}Foreground1`]:S[r].tint30,[`colorStatus${o}Foreground2`]:S[r].tint40,[`colorStatus${o}Foreground3`]:S[r].tint20,[`colorStatus${o}BorderActive`]:S[r].tint30,[`colorStatus${o}ForegroundInverted`]:S[r].shade10,[`colorStatus${o}Border1`]:S[r].primary,[`colorStatus${o}Border2`]:S[r].tint20};return Object.assign(t,n)},{});Ge.colorStatusDangerBackground3Hover=S[U.danger].shade10;Ge.colorStatusDangerBackground3Pressed=S[U.danger].shade20;Ge.colorStatusDangerForeground3=S[U.danger].tint40;Ge.colorStatusDangerBorder2=S[U.danger].tint30;Ge.colorStatusSuccessForeground3=S[U.success].tint40;Ge.colorStatusSuccessBorder2=S[U.success].tint40;Ge.colorStatusWarningForegroundInverted=S[U.warning].shade20;var zt=sl(yo);var cl=t=>({colorNeutralForeground1:b,colorNeutralForeground1Hover:b,colorNeutralForeground1Pressed:b,colorNeutralForeground1Selected:b,colorNeutralForeground2:s[84],colorNeutralForeground2Hover:b,colorNeutralForeground2Pressed:b,colorNeutralForeground2Selected:b,colorNeutralForeground2BrandHover:t[100],colorNeutralForeground2BrandPressed:t[90],colorNeutralForeground2BrandSelected:t[100],colorNeutralForeground3:s[68],colorNeutralForeground3Hover:s[84],colorNeutralForeground3Pressed:s[84],colorNeutralForeground3Selected:s[84],colorNeutralForeground3BrandHover:t[100],colorNeutralForeground3BrandPressed:t[90],colorNeutralForeground3BrandSelected:t[100],colorNeutralForeground4:s[60],colorNeutralForeground5:s[68],colorNeutralForeground5Hover:b,colorNeutralForeground5Pressed:b,colorNeutralForeground5Selected:b,colorNeutralForegroundDisabled:s[36],colorNeutralForegroundInvertedDisabled:z[40],colorBrandForegroundLink:t[100],colorBrandForegroundLinkHover:t[110],colorBrandForegroundLinkPressed:t[90],colorBrandForegroundLinkSelected:t[100],colorNeutralForeground2Link:s[84],colorNeutralForeground2LinkHover:b,colorNeutralForeground2LinkPressed:b,colorNeutralForeground2LinkSelected:b,colorCompoundBrandForeground1:t[100],colorCompoundBrandForeground1Hover:t[110],colorCompoundBrandForeground1Pressed:t[90],colorBrandForeground1:t[100],colorBrandForeground2:t[110],colorBrandForeground2Hover:t[130],colorBrandForeground2Pressed:t[160],colorNeutralForeground1Static:s[14],colorNeutralForegroundStaticInverted:b,colorNeutralForegroundInverted:s[14],colorNeutralForegroundInvertedHover:s[14],colorNeutralForegroundInvertedPressed:s[14],colorNeutralForegroundInvertedSelected:s[14],colorNeutralForegroundInverted2:s[14],colorNeutralForegroundOnBrand:b,colorNeutralForegroundInvertedLink:b,colorNeutralForegroundInvertedLinkHover:b,colorNeutralForegroundInvertedLinkPressed:b,colorNeutralForegroundInvertedLinkSelected:b,colorBrandForegroundInverted:t[80],colorBrandForegroundInvertedHover:t[70],colorBrandForegroundInvertedPressed:t[60],colorBrandForegroundOnLight:t[80],colorBrandForegroundOnLightHover:t[70],colorBrandForegroundOnLightPressed:t[50],colorBrandForegroundOnLightSelected:t[60],colorNeutralBackground1:s[16],colorNeutralBackground1Hover:s[24],colorNeutralBackground1Pressed:s[12],colorNeutralBackground1Selected:s[22],colorNeutralBackground2:s[12],colorNeutralBackground2Hover:s[20],colorNeutralBackground2Pressed:s[8],colorNeutralBackground2Selected:s[18],colorNeutralBackground3:s[8],colorNeutralBackground3Hover:s[16],colorNeutralBackground3Pressed:s[4],colorNeutralBackground3Selected:s[14],colorNeutralBackground4:s[4],colorNeutralBackground4Hover:s[12],colorNeutralBackground4Pressed:Mt,colorNeutralBackground4Selected:s[10],colorNeutralBackground5:Mt,colorNeutralBackground5Hover:s[8],colorNeutralBackground5Pressed:s[2],colorNeutralBackground5Selected:s[6],colorNeutralBackground6:s[20],colorNeutralBackground7:"#00000000",colorNeutralBackground7Hover:s[10],colorNeutralBackground7Pressed:s[4],colorNeutralBackground7Selected:"#00000000",colorNeutralBackground8:s[16],colorNeutralBackgroundInverted:b,colorNeutralBackgroundInvertedHover:s[96],colorNeutralBackgroundInvertedPressed:s[88],colorNeutralBackgroundInvertedSelected:s[92],colorNeutralBackgroundStatic:s[24],colorNeutralBackgroundAlpha:Bs[50],colorNeutralBackgroundAlpha2:Ns[70],colorSubtleBackground:"transparent",colorSubtleBackgroundHover:s[22],colorSubtleBackgroundPressed:s[18],colorSubtleBackgroundSelected:s[20],colorSubtleBackgroundLightAlphaHover:kn[80],colorSubtleBackgroundLightAlphaPressed:kn[50],colorSubtleBackgroundLightAlphaSelected:"transparent",colorSubtleBackgroundInverted:"transparent",colorSubtleBackgroundInvertedHover:ue[10],colorSubtleBackgroundInvertedPressed:ue[30],colorSubtleBackgroundInvertedSelected:ue[20],colorTransparentBackground:"transparent",colorTransparentBackgroundHover:"transparent",colorTransparentBackgroundPressed:"transparent",colorTransparentBackgroundSelected:"transparent",colorNeutralBackgroundDisabled:s[8],colorNeutralBackgroundDisabled2:s[16],colorNeutralBackgroundInvertedDisabled:z[10],colorNeutralStencil1:s[34],colorNeutralStencil2:s[20],colorNeutralStencil1Alpha:z[10],colorNeutralStencil2Alpha:z[5],colorBackgroundOverlay:ue[50],colorScrollbarOverlay:z[60],colorBrandBackground:t[70],colorBrandBackgroundHover:t[80],colorBrandBackgroundPressed:t[40],colorBrandBackgroundSelected:t[60],colorCompoundBrandBackground:t[100],colorCompoundBrandBackgroundHover:t[110],colorCompoundBrandBackgroundPressed:t[90],colorBrandBackgroundStatic:t[80],colorBrandBackground2:t[20],colorBrandBackground2Hover:t[40],colorBrandBackground2Pressed:t[10],colorBrandBackground3Static:t[60],colorBrandBackground4Static:t[40],colorBrandBackgroundInverted:b,colorBrandBackgroundInvertedHover:t[160],colorBrandBackgroundInvertedPressed:t[140],colorBrandBackgroundInvertedSelected:t[150],colorNeutralCardBackground:s[20],colorNeutralCardBackgroundHover:s[24],colorNeutralCardBackgroundPressed:s[18],colorNeutralCardBackgroundSelected:s[22],colorNeutralCardBackgroundDisabled:s[8],colorNeutralStrokeAccessible:s[68],colorNeutralStrokeAccessibleHover:s[74],colorNeutralStrokeAccessiblePressed:s[70],colorNeutralStrokeAccessibleSelected:t[100],colorNeutralStroke1:s[40],colorNeutralStroke1Hover:s[46],colorNeutralStroke1Pressed:s[42],colorNeutralStroke1Selected:s[44],colorNeutralStroke2:s[32],colorNeutralStroke3:s[24],colorNeutralStroke4:s[24],colorNeutralStroke4Hover:s[18],colorNeutralStroke4Pressed:s[14],colorNeutralStroke4Selected:s[24],colorNeutralStrokeSubtle:s[4],colorNeutralStrokeOnBrand:s[16],colorNeutralStrokeOnBrand2:b,colorNeutralStrokeOnBrand2Hover:b,colorNeutralStrokeOnBrand2Pressed:b,colorNeutralStrokeOnBrand2Selected:b,colorBrandStroke1:t[100],colorBrandStroke2:t[50],colorBrandStroke2Hover:t[50],colorBrandStroke2Pressed:t[30],colorBrandStroke2Contrast:t[50],colorCompoundBrandStroke:t[100],colorCompoundBrandStrokeHover:t[110],colorCompoundBrandStrokePressed:t[90],colorNeutralStrokeDisabled:s[26],colorNeutralStrokeDisabled2:s[24],colorNeutralStrokeInvertedDisabled:z[40],colorTransparentStroke:"transparent",colorTransparentStrokeInteractive:"transparent",colorTransparentStrokeDisabled:"transparent",colorNeutralStrokeAlpha:z[10],colorNeutralStrokeAlpha2:z[20],colorStrokeFocus1:Mt,colorStrokeFocus2:b,colorNeutralShadowAmbient:"rgba(0,0,0,0.24)",colorNeutralShadowKey:"rgba(0,0,0,0.28)",colorNeutralShadowAmbientLighter:"rgba(0,0,0,0.12)",colorNeutralShadowKeyLighter:"rgba(0,0,0,0.14)",colorNeutralShadowAmbientDarker:"rgba(0,0,0,0.40)",colorNeutralShadowKeyDarker:"rgba(0,0,0,0.48)",colorBrandShadowAmbient:"rgba(0,0,0,0.30)",colorBrandShadowKey:"rgba(0,0,0,0.25)"});var dl=t=>{let e=cl(t);return{...mr,...br,...vr,...xr,...kr,...yr,...ko,...xo,...vo,...bo,...e,...ll,...Ge,..._t(e.colorNeutralShadowAmbient,e.colorNeutralShadowKey),..._t(e.colorBrandShadowAmbient,e.colorBrandShadowKey,"Brand")}};var Sr=dl(yo);window.fluentSetTheme=t=>vn(t?Sr:zt);vn(zt);})();
