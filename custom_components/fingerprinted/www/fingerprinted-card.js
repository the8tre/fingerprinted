/******************************************************************************
Copyright (c) Microsoft Corporation.

Permission to use, copy, modify, and/or distribute this software for any
purpose with or without fee is hereby granted.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH
REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY
AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT,
INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM
LOSS OF USE, DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR
OTHER TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR
PERFORMANCE OF THIS SOFTWARE.
***************************************************************************** */
/* global Reflect, Promise, SuppressedError, Symbol, Iterator */


function __decorate(decorators, target, key, desc) {
    var c = arguments.length, r = c < 3 ? target : desc === null ? desc = Object.getOwnPropertyDescriptor(target, key) : desc, d;
    if (typeof Reflect === "object" && typeof Reflect.decorate === "function") r = Reflect.decorate(decorators, target, key, desc);
    else for (var i = decorators.length - 1; i >= 0; i--) if (d = decorators[i]) r = (c < 3 ? d(r) : c > 3 ? d(target, key, r) : d(target, key)) || r;
    return c > 3 && r && Object.defineProperty(target, key, r), r;
}

typeof SuppressedError === "function" ? SuppressedError : function (error, suppressed, message) {
    var e = new Error(message);
    return e.name = "SuppressedError", e.error = error, e.suppressed = suppressed, e;
};

/**
 * @license
 * Copyright 2019 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */
const t$1=globalThis,e$2=t$1.ShadowRoot&&(void 0===t$1.ShadyCSS||t$1.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,s$2=Symbol(),o$4=new WeakMap;let n$3 = class n{constructor(t,e,o){if(this._$cssResult$=true,o!==s$2)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=e;}get styleSheet(){let t=this.o;const s=this.t;if(e$2&&void 0===t){const e=void 0!==s&&1===s.length;e&&(t=o$4.get(s)),void 0===t&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),e&&o$4.set(s,t));}return t}toString(){return this.cssText}};const r$4=t=>new n$3("string"==typeof t?t:t+"",void 0,s$2),i$3=(t,...e)=>{const o=1===t.length?t[0]:e.reduce((e,s,o)=>e+(t=>{if(true===t._$cssResult$)return t.cssText;if("number"==typeof t)return t;throw Error("Value passed to 'css' function must be a 'css' function result: "+t+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(s)+t[o+1],t[0]);return new n$3(o,t,s$2)},S$1=(s,o)=>{if(e$2)s.adoptedStyleSheets=o.map(t=>t instanceof CSSStyleSheet?t:t.styleSheet);else for(const e of o){const o=document.createElement("style"),n=t$1.litNonce;void 0!==n&&o.setAttribute("nonce",n),o.textContent=e.cssText,s.appendChild(o);}},c$2=e$2?t=>t:t=>t instanceof CSSStyleSheet?(t=>{let e="";for(const s of t.cssRules)e+=s.cssText;return r$4(e)})(t):t;

/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */const{is:i$2,defineProperty:e$1,getOwnPropertyDescriptor:h$1,getOwnPropertyNames:r$3,getOwnPropertySymbols:o$3,getPrototypeOf:n$2}=Object,a$1=globalThis,c$1=a$1.trustedTypes,l$1=c$1?c$1.emptyScript:"",p$1=a$1.reactiveElementPolyfillSupport,d$1=(t,s)=>t,u$1={toAttribute(t,s){switch(s){case Boolean:t=t?l$1:null;break;case Object:case Array:t=null==t?t:JSON.stringify(t);}return t},fromAttribute(t,s){let i=t;switch(s){case Boolean:i=null!==t;break;case Number:i=null===t?null:Number(t);break;case Object:case Array:try{i=JSON.parse(t);}catch(t){i=null;}}return i}},f$1=(t,s)=>!i$2(t,s),b$1={attribute:true,type:String,converter:u$1,reflect:false,useDefault:false,hasChanged:f$1};Symbol.metadata??=Symbol("metadata"),a$1.litPropertyMetadata??=new WeakMap;let y$1 = class y extends HTMLElement{static addInitializer(t){this._$Ei(),(this.l??=[]).push(t);}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,s=b$1){if(s.state&&(s.attribute=false),this._$Ei(),this.prototype.hasOwnProperty(t)&&((s=Object.create(s)).wrapped=true),this.elementProperties.set(t,s),!s.noAccessor){const i=Symbol(),h=this.getPropertyDescriptor(t,i,s);void 0!==h&&e$1(this.prototype,t,h);}}static getPropertyDescriptor(t,s,i){const{get:e,set:r}=h$1(this.prototype,t)??{get(){return this[s]},set(t){this[s]=t;}};return {get:e,set(s){const h=e?.call(this);r?.call(this,s),this.requestUpdate(t,h,i);},configurable:true,enumerable:true}}static getPropertyOptions(t){return this.elementProperties.get(t)??b$1}static _$Ei(){if(this.hasOwnProperty(d$1("elementProperties")))return;const t=n$2(this);t.finalize(),void 0!==t.l&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties);}static finalize(){if(this.hasOwnProperty(d$1("finalized")))return;if(this.finalized=true,this._$Ei(),this.hasOwnProperty(d$1("properties"))){const t=this.properties,s=[...r$3(t),...o$3(t)];for(const i of s)this.createProperty(i,t[i]);}const t=this[Symbol.metadata];if(null!==t){const s=litPropertyMetadata.get(t);if(void 0!==s)for(const[t,i]of s)this.elementProperties.set(t,i);}this._$Eh=new Map;for(const[t,s]of this.elementProperties){const i=this._$Eu(t,s);void 0!==i&&this._$Eh.set(i,t);}this.elementStyles=this.finalizeStyles(this.styles);}static finalizeStyles(s){const i=[];if(Array.isArray(s)){const e=new Set(s.flat(1/0).reverse());for(const s of e)i.unshift(c$2(s));}else void 0!==s&&i.push(c$2(s));return i}static _$Eu(t,s){const i=s.attribute;return  false===i?void 0:"string"==typeof i?i:"string"==typeof t?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=false,this.hasUpdated=false,this._$Em=null,this._$Ev();}_$Ev(){this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(t=>t(this));}addController(t){(this._$EO??=new Set).add(t),void 0!==this.renderRoot&&this.isConnected&&t.hostConnected?.();}removeController(t){this._$EO?.delete(t);}_$E_(){const t=new Map,s=this.constructor.elementProperties;for(const i of s.keys())this.hasOwnProperty(i)&&(t.set(i,this[i]),delete this[i]);t.size>0&&(this._$Ep=t);}createRenderRoot(){const t=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return S$1(t,this.constructor.elementStyles),t}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(true),this._$EO?.forEach(t=>t.hostConnected?.());}enableUpdating(t){}disconnectedCallback(){this._$EO?.forEach(t=>t.hostDisconnected?.());}attributeChangedCallback(t,s,i){this._$AK(t,i);}_$ET(t,s){const i=this.constructor.elementProperties.get(t),e=this.constructor._$Eu(t,i);if(void 0!==e&&true===i.reflect){const h=(void 0!==i.converter?.toAttribute?i.converter:u$1).toAttribute(s,i.type);this._$Em=t,null==h?this.removeAttribute(e):this.setAttribute(e,h),this._$Em=null;}}_$AK(t,s){const i=this.constructor,e=i._$Eh.get(t);if(void 0!==e&&this._$Em!==e){const t=i.getPropertyOptions(e),h="function"==typeof t.converter?{fromAttribute:t.converter}:void 0!==t.converter?.fromAttribute?t.converter:u$1;this._$Em=e;const r=h.fromAttribute(s,t.type);this[e]=r??this._$Ej?.get(e)??r,this._$Em=null;}}requestUpdate(t,s,i,e=false,h){if(void 0!==t){const r=this.constructor;if(false===e&&(h=this[t]),i??=r.getPropertyOptions(t),!((i.hasChanged??f$1)(h,s)||i.useDefault&&i.reflect&&h===this._$Ej?.get(t)&&!this.hasAttribute(r._$Eu(t,i))))return;this.C(t,s,i);} false===this.isUpdatePending&&(this._$ES=this._$EP());}C(t,s,{useDefault:i,reflect:e,wrapped:h},r){i&&!(this._$Ej??=new Map).has(t)&&(this._$Ej.set(t,r??s??this[t]),true!==h||void 0!==r)||(this._$AL.has(t)||(this.hasUpdated||i||(s=void 0),this._$AL.set(t,s)),true===e&&this._$Em!==t&&(this._$Eq??=new Set).add(t));}async _$EP(){this.isUpdatePending=true;try{await this._$ES;}catch(t){Promise.reject(t);}const t=this.scheduleUpdate();return null!=t&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(const[t,s]of this._$Ep)this[t]=s;this._$Ep=void 0;}const t=this.constructor.elementProperties;if(t.size>0)for(const[s,i]of t){const{wrapped:t}=i,e=this[s];true!==t||this._$AL.has(s)||void 0===e||this.C(s,void 0,i,e);}}let t=false;const s=this._$AL;try{t=this.shouldUpdate(s),t?(this.willUpdate(s),this._$EO?.forEach(t=>t.hostUpdate?.()),this.update(s)):this._$EM();}catch(s){throw t=false,this._$EM(),s}t&&this._$AE(s);}willUpdate(t){}_$AE(t){this._$EO?.forEach(t=>t.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=true,this.firstUpdated(t)),this.updated(t);}_$EM(){this._$AL=new Map,this.isUpdatePending=false;}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return  true}update(t){this._$Eq&&=this._$Eq.forEach(t=>this._$ET(t,this[t])),this._$EM();}updated(t){}firstUpdated(t){}};y$1.elementStyles=[],y$1.shadowRootOptions={mode:"open"},y$1[d$1("elementProperties")]=new Map,y$1[d$1("finalized")]=new Map,p$1?.({ReactiveElement:y$1}),(a$1.reactiveElementVersions??=[]).push("2.1.2");

/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */
const t=globalThis,i$1=t=>t,s$1=t.trustedTypes,e=s$1?s$1.createPolicy("lit-html",{createHTML:t=>t}):void 0,h="$lit$",o$2=`lit$${Math.random().toFixed(9).slice(2)}$`,n$1="?"+o$2,r$2=`<${n$1}>`,l=document,c=()=>l.createComment(""),a=t=>null===t||"object"!=typeof t&&"function"!=typeof t,u=Array.isArray,d=t=>u(t)||"function"==typeof t?.[Symbol.iterator],f="[ \t\n\f\r]",v=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,_=/-->/g,m=/>/g,p=RegExp(`>|${f}(?:([^\\s"'>=/]+)(${f}*=${f}*(?:[^ \t\n\f\r"'\`<>=]|("|')|))|$)`,"g"),g=/'/g,$=/"/g,y=/^(?:script|style|textarea|title)$/i,x=t=>(i,...s)=>({_$litType$:t,strings:i,values:s}),b=x(1),E=Symbol.for("lit-noChange"),A=Symbol.for("lit-nothing"),C=new WeakMap,P=l.createTreeWalker(l,129);function V(t,i){if(!u(t)||!t.hasOwnProperty("raw"))throw Error("invalid template strings array");return void 0!==e?e.createHTML(i):i}const N=(t,i)=>{const s=t.length-1,e=[];let n,l=2===i?"<svg>":3===i?"<math>":"",c=v;for(let i=0;i<s;i++){const s=t[i];let a,u,d=-1,f=0;for(;f<s.length&&(c.lastIndex=f,u=c.exec(s),null!==u);)f=c.lastIndex,c===v?"!--"===u[1]?c=_:void 0!==u[1]?c=m:void 0!==u[2]?(y.test(u[2])&&(n=RegExp("</"+u[2],"g")),c=p):void 0!==u[3]&&(c=p):c===p?">"===u[0]?(c=n??v,d=-1):void 0===u[1]?d=-2:(d=c.lastIndex-u[2].length,a=u[1],c=void 0===u[3]?p:'"'===u[3]?$:g):c===$||c===g?c=p:c===_||c===m?c=v:(c=p,n=void 0);const x=c===p&&t[i+1].startsWith("/>")?" ":"";l+=c===v?s+r$2:d>=0?(e.push(a),s.slice(0,d)+h+s.slice(d)+o$2+x):s+o$2+(-2===d?i:x);}return [V(t,l+(t[s]||"<?>")+(2===i?"</svg>":3===i?"</math>":"")),e]};class S{constructor({strings:t,_$litType$:i},e){let r;this.parts=[];let l=0,a=0;const u=t.length-1,d=this.parts,[f,v]=N(t,i);if(this.el=S.createElement(f,e),P.currentNode=this.el.content,2===i||3===i){const t=this.el.content.firstChild;t.replaceWith(...t.childNodes);}for(;null!==(r=P.nextNode())&&d.length<u;){if(1===r.nodeType){if(r.hasAttributes())for(const t of r.getAttributeNames())if(t.endsWith(h)){const i=v[a++],s=r.getAttribute(t).split(o$2),e=/([.?@])?(.*)/.exec(i);d.push({type:1,index:l,name:e[2],strings:s,ctor:"."===e[1]?I:"?"===e[1]?L:"@"===e[1]?z:H}),r.removeAttribute(t);}else t.startsWith(o$2)&&(d.push({type:6,index:l}),r.removeAttribute(t));if(y.test(r.tagName)){const t=r.textContent.split(o$2),i=t.length-1;if(i>0){r.textContent=s$1?s$1.emptyScript:"";for(let s=0;s<i;s++)r.append(t[s],c()),P.nextNode(),d.push({type:2,index:++l});r.append(t[i],c());}}}else if(8===r.nodeType)if(r.data===n$1)d.push({type:2,index:l});else {let t=-1;for(;-1!==(t=r.data.indexOf(o$2,t+1));)d.push({type:7,index:l}),t+=o$2.length-1;}l++;}}static createElement(t,i){const s=l.createElement("template");return s.innerHTML=t,s}}function M(t,i,s=t,e){if(i===E)return i;let h=void 0!==e?s._$Co?.[e]:s._$Cl;const o=a(i)?void 0:i._$litDirective$;return h?.constructor!==o&&(h?._$AO?.(false),void 0===o?h=void 0:(h=new o(t),h._$AT(t,s,e)),void 0!==e?(s._$Co??=[])[e]=h:s._$Cl=h),void 0!==h&&(i=M(t,h._$AS(t,i.values),h,e)),i}class R{constructor(t,i){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=i;}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){const{el:{content:i},parts:s}=this._$AD,e=(t?.creationScope??l).importNode(i,true);P.currentNode=e;let h=P.nextNode(),o=0,n=0,r=s[0];for(;void 0!==r;){if(o===r.index){let i;2===r.type?i=new k(h,h.nextSibling,this,t):1===r.type?i=new r.ctor(h,r.name,r.strings,this,t):6===r.type&&(i=new Z(h,this,t)),this._$AV.push(i),r=s[++n];}o!==r?.index&&(h=P.nextNode(),o++);}return P.currentNode=l,e}p(t){let i=0;for(const s of this._$AV) void 0!==s&&(void 0!==s.strings?(s._$AI(t,s,i),i+=s.strings.length-2):s._$AI(t[i])),i++;}}class k{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(t,i,s,e){this.type=2,this._$AH=A,this._$AN=void 0,this._$AA=t,this._$AB=i,this._$AM=s,this.options=e,this._$Cv=e?.isConnected??true;}get parentNode(){let t=this._$AA.parentNode;const i=this._$AM;return void 0!==i&&11===t?.nodeType&&(t=i.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,i=this){t=M(this,t,i),a(t)?t===A||null==t||""===t?(this._$AH!==A&&this._$AR(),this._$AH=A):t!==this._$AH&&t!==E&&this._(t):void 0!==t._$litType$?this.$(t):void 0!==t.nodeType?this.T(t):d(t)?this.k(t):this._(t);}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t));}_(t){this._$AH!==A&&a(this._$AH)?this._$AA.nextSibling.data=t:this.T(l.createTextNode(t)),this._$AH=t;}$(t){const{values:i,_$litType$:s}=t,e="number"==typeof s?this._$AC(t):(void 0===s.el&&(s.el=S.createElement(V(s.h,s.h[0]),this.options)),s);if(this._$AH?._$AD===e)this._$AH.p(i);else {const t=new R(e,this),s=t.u(this.options);t.p(i),this.T(s),this._$AH=t;}}_$AC(t){let i=C.get(t.strings);return void 0===i&&C.set(t.strings,i=new S(t)),i}k(t){u(this._$AH)||(this._$AH=[],this._$AR());const i=this._$AH;let s,e=0;for(const h of t)e===i.length?i.push(s=new k(this.O(c()),this.O(c()),this,this.options)):s=i[e],s._$AI(h),e++;e<i.length&&(this._$AR(s&&s._$AB.nextSibling,e),i.length=e);}_$AR(t=this._$AA.nextSibling,s){for(this._$AP?.(false,true,s);t!==this._$AB;){const s=i$1(t).nextSibling;i$1(t).remove(),t=s;}}setConnected(t){ void 0===this._$AM&&(this._$Cv=t,this._$AP?.(t));}}class H{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,i,s,e,h){this.type=1,this._$AH=A,this._$AN=void 0,this.element=t,this.name=i,this._$AM=e,this.options=h,s.length>2||""!==s[0]||""!==s[1]?(this._$AH=Array(s.length-1).fill(new String),this.strings=s):this._$AH=A;}_$AI(t,i=this,s,e){const h=this.strings;let o=false;if(void 0===h)t=M(this,t,i,0),o=!a(t)||t!==this._$AH&&t!==E,o&&(this._$AH=t);else {const e=t;let n,r;for(t=h[0],n=0;n<h.length-1;n++)r=M(this,e[s+n],i,n),r===E&&(r=this._$AH[n]),o||=!a(r)||r!==this._$AH[n],r===A?t=A:t!==A&&(t+=(r??"")+h[n+1]),this._$AH[n]=r;}o&&!e&&this.j(t);}j(t){t===A?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,t??"");}}class I extends H{constructor(){super(...arguments),this.type=3;}j(t){this.element[this.name]=t===A?void 0:t;}}class L extends H{constructor(){super(...arguments),this.type=4;}j(t){this.element.toggleAttribute(this.name,!!t&&t!==A);}}class z extends H{constructor(t,i,s,e,h){super(t,i,s,e,h),this.type=5;}_$AI(t,i=this){if((t=M(this,t,i,0)??A)===E)return;const s=this._$AH,e=t===A&&s!==A||t.capture!==s.capture||t.once!==s.once||t.passive!==s.passive,h=t!==A&&(s===A||e);e&&this.element.removeEventListener(this.name,this,s),h&&this.element.addEventListener(this.name,this,t),this._$AH=t;}handleEvent(t){"function"==typeof this._$AH?this._$AH.call(this.options?.host??this.element,t):this._$AH.handleEvent(t);}}class Z{constructor(t,i,s){this.element=t,this.type=6,this._$AN=void 0,this._$AM=i,this.options=s;}get _$AU(){return this._$AM._$AU}_$AI(t){M(this,t);}}const B=t.litHtmlPolyfillSupport;B?.(S,k),(t.litHtmlVersions??=[]).push("3.3.3");const D=(t,i,s)=>{const e=s?.renderBefore??i;let h=e._$litPart$;if(void 0===h){const t=s?.renderBefore??null;e._$litPart$=h=new k(i.insertBefore(c(),t),t,void 0,s??{});}return h._$AI(t),h};

/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */const s=globalThis;class i extends y$1{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0;}createRenderRoot(){const t=super.createRenderRoot();return this.renderOptions.renderBefore??=t.firstChild,t}update(t){const r=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=D(r,this.renderRoot,this.renderOptions);}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(true);}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(false);}render(){return E}}i._$litElement$=true,i["finalized"]=true,s.litElementHydrateSupport?.({LitElement:i});const o$1=s.litElementPolyfillSupport;o$1?.({LitElement:i});(s.litElementVersions??=[]).push("4.2.2");

/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */const o={attribute:true,type:String,converter:u$1,reflect:false,hasChanged:f$1},r$1=(t=o,e,r)=>{const{kind:n,metadata:i}=r;let s=globalThis.litPropertyMetadata.get(i);if(void 0===s&&globalThis.litPropertyMetadata.set(i,s=new Map),"setter"===n&&((t=Object.create(t)).wrapped=true),s.set(r.name,t),"accessor"===n){const{name:o}=r;return {set(r){const n=e.get.call(this);e.set.call(this,r),this.requestUpdate(o,n,t,true,r);},init(e){return void 0!==e&&this.C(o,void 0,t,e),e}}}if("setter"===n){const{name:o}=r;return function(r){const n=this[o];e.call(this,r),this.requestUpdate(o,n,t,true,r);}}throw Error("Unsupported decorator location: "+n)};function n(t){return (e,o)=>"object"==typeof o?r$1(t,e,o):((t,e,o)=>{const r=e.hasOwnProperty(o);return e.constructor.createProperty(o,t),r?Object.getOwnPropertyDescriptor(e,o):void 0})(t,e,o)}

/**
 * @license
 * Copyright 2017 Google LLC
 * SPDX-License-Identifier: BSD-3-Clause
 */function r(r){return n({...r,state:true,attribute:false})}

var _a;
const TRANSLATIONS = {
    en: {
        no_users: "No users configured.",
        add_user: "+ Add user",
        enroll: "+ New fingerprint",
        delete_user_label: "Delete user",
        delete_label: "Delete",
        no_fingers: "No fingerprints enrolled.",
        add_user_title: "Add user",
        link_person_hint: "Link to an existing HA person:",
        pick_person: "— pick a person —",
        name_hint: "Or add by plain name:",
        name_only_hint: "Enter a name:",
        name_placeholder: "Name",
        add: "Add",
        cancel: "Cancel",
        adding: "Adding user…",
        pick_finger: "Pick a finger for",
        enrolling: "Enrolling",
        for: "for",
        place_finger: "Place finger on reader:",
        enrolled_slot: "enrolled in slot",
        enrollment_failed_prefix: "Enrollment failed:",
        enrollment_failed_reader: "Reader reported enrollment failed.",
        close: "Close",
        delete_finger_confirm: "Delete",
        delete_finger_slot: "slot",
        delete_user_confirm: "Delete user",
        delete_user_all_fingers: "and all their enrolled fingerprints?",
    },
    fr: {
        no_users: "Aucun utilisateur configuré.",
        add_user: "+ Ajouter un utilisateur",
        enroll: "+ Nouvelle empreinte",
        delete_user_label: "Supprimer l'utilisateur",
        delete_label: "Supprimer",
        no_fingers: "Aucune empreinte enregistrée.",
        add_user_title: "Ajouter un utilisateur",
        link_person_hint: "Lier à une personne HA existante :",
        pick_person: "— choisir une personne —",
        name_hint: "Ou ajouter par nom simple :",
        name_only_hint: "Saisir un nom :",
        name_placeholder: "Nom",
        add: "Ajouter",
        cancel: "Annuler",
        adding: "Ajout en cours…",
        pick_finger: "Choisir un doigt pour",
        enrolling: "Enregistrement de",
        for: "pour",
        place_finger: "Poser le doigt sur le lecteur :",
        enrolled_slot: "enregistré dans l'emplacement",
        enrollment_failed_prefix: "Échec de l'enregistrement :",
        enrollment_failed_reader: "Le lecteur a signalé un échec d'enregistrement.",
        close: "Fermer",
        delete_finger_confirm: "Supprimer",
        delete_finger_slot: "emplacement",
        delete_user_confirm: "Supprimer l'utilisateur",
        delete_user_all_fingers: "et toutes ses empreintes enregistrées ?",
    },
    de: {
        no_users: "Keine Benutzer konfiguriert.",
        add_user: "+ Benutzer hinzufügen",
        enroll: "+ Neuer Fingerabdruck",
        delete_user_label: "Benutzer löschen",
        delete_label: "Löschen",
        no_fingers: "Keine Fingerabdrücke registriert.",
        add_user_title: "Benutzer hinzufügen",
        link_person_hint: "Mit einer vorhandenen HA-Person verknüpfen:",
        pick_person: "— Person wählen —",
        name_hint: "Oder nach Name hinzufügen:",
        name_only_hint: "Namen eingeben:",
        name_placeholder: "Name",
        add: "Hinzufügen",
        cancel: "Abbrechen",
        adding: "Benutzer wird hinzugefügt…",
        pick_finger: "Finger wählen für",
        enrolling: "Registrierung von",
        for: "für",
        place_finger: "Finger auf den Leser legen:",
        enrolled_slot: "in Slot registriert",
        enrollment_failed_prefix: "Registrierung fehlgeschlagen:",
        enrollment_failed_reader: "Der Leser hat einen Fehler gemeldet.",
        close: "Schließen",
        delete_finger_confirm: "Löschen",
        delete_finger_slot: "Slot",
        delete_user_confirm: "Benutzer löschen",
        delete_user_all_fingers: "und alle registrierten Fingerabdrücke?",
    },
};
// ---- finger display names ---------------------------------------------------
const FINGER_LABELS = {
    en: {
        left_thumb: "Left thumb", left_index: "Left index", left_middle: "Left middle",
        left_ring: "Left ring", left_little: "Left little",
        right_thumb: "Right thumb", right_index: "Right index", right_middle: "Right middle",
        right_ring: "Right ring", right_little: "Right little",
    },
    fr: {
        left_thumb: "Pouce gauche", left_index: "Index gauche", left_middle: "Majeur gauche",
        left_ring: "Annulaire gauche", left_little: "Auriculaire gauche",
        right_thumb: "Pouce droit", right_index: "Index droit", right_middle: "Majeur droit",
        right_ring: "Annulaire droit", right_little: "Auriculaire droit",
    },
    de: {
        left_thumb: "Linker Daumen", left_index: "Linker Zeigefinger", left_middle: "Linker Mittelfinger",
        left_ring: "Linker Ringfinger", left_little: "Linker kleiner Finger",
        right_thumb: "Rechter Daumen", right_index: "Rechter Zeigefinger", right_middle: "Rechter Mittelfinger",
        right_ring: "Rechter Ringfinger", right_little: "Rechter kleiner Finger",
    },
};
const LEFT_FINGERS = ["left_thumb", "left_index", "left_middle", "left_ring", "left_little"];
const RIGHT_FINGERS = ["right_thumb", "right_index", "right_middle", "right_ring", "right_little"];
// ---- card -------------------------------------------------------------------
class FingerprintedCard extends i {
    set hass(hass) {
        const firstSet = !this._hass;
        this._hass = hass;
        if (firstSet) {
            this._loadUsers();
            this._subscribeEvents();
        }
    }
    get hass() { return this._hass; }
    constructor() {
        super();
        this._config = {};
        this._users = [];
        this._readerName = "Fingerprinted";
        this._entryId = "";
        this._enroll = { kind: "idle" };
        this._confirmDelete = null;
        this._confirmDeleteUser = null;
        this._addUser = { kind: "idle" };
        this._error = null;
        this._users = [];
        this._readerName = "Fingerprinted";
        this._entryId = "";
        this._enroll = { kind: "idle" };
        this._confirmDelete = null;
        this._confirmDeleteUser = null;
        this._addUser = { kind: "idle" };
        this._error = null;
    }
    _lang() {
        const l = this._hass?.language ?? "en";
        if (l.startsWith("fr"))
            return "fr";
        if (l.startsWith("de"))
            return "de";
        return "en";
    }
    _t(key) {
        return TRANSLATIONS[this._lang()][key] ?? TRANSLATIONS.en[key] ?? key;
    }
    _finger(key) {
        return FINGER_LABELS[this._lang()][key] ?? FINGER_LABELS.en[key] ?? key;
    }
    setConfig(config) {
        this._config = config;
    }
    static getConfigElement() {
        return document.createElement("fingerprinted-card-editor");
    }
    static getStubConfig() {
        return {};
    }
    connectedCallback() {
        super.connectedCallback();
    }
    disconnectedCallback() {
        super.disconnectedCallback();
        try {
            this._unsubEvents?.();
        }
        catch { /* stale sub */ }
        this._unsubEvents = undefined;
        if (this._pollInterval) {
            clearInterval(this._pollInterval);
            this._pollInterval = undefined;
        }
    }
    _errMsg(e) {
        if (e && typeof e === "object") {
            const o = e;
            if (typeof o.message === "string")
                return o.message;
            if (typeof o.error === "string")
                return o.error;
        }
        return String(e);
    }
    async _pollReaderName() {
        try {
            const result = (await this._hass.callService("fingerprinted", "list_users", this._config.reader ? { reader: this._config.reader } : {}, undefined, false, true));
            const name = result.response.reader_name;
            if (name && name !== this._readerName) {
                console.log("fingerprinted: reader renamed to", name);
                this._readerName = name;
            }
        }
        catch { /* ignore poll errors */ }
    }
    async _loadUsers() {
        try {
            const result = (await this._hass.callService("fingerprinted", "list_users", this._config.reader ? { reader: this._config.reader } : {}, undefined, false, true));
            this._readerName = result.response.reader_name ?? "Fingerprinted";
            this._entryId = result.response.entry_id ?? "";
            this._users = result.response.users ?? [];
            this._error = null;
        }
        catch (e) {
            this._error = this._errMsg(e);
            console.error("fingerprinted list_users failed", e);
        }
    }
    async _subscribeEvents() {
        try {
            this._unsubEvents?.();
        }
        catch { /* stale sub */ }
        this._unsubEvents = undefined;
        try {
            this._unsubEvents = await this.hass.connection.subscribeEvents((ev) => this._onFingerprintedEvent(ev.data), "fingerprinted_event");
        }
        catch (e) {
            console.error("fingerprinted: event subscription failed", e);
        }
        if (this._pollInterval)
            clearInterval(this._pollInterval);
        this._pollInterval = setInterval(() => this._pollReaderName(), 10000);
    }
    _onFingerprintedEvent(ev) {
        const enroll = this._enroll;
        if (enroll.kind === "scanning") {
            if (ev.type === "enrollment_scan") {
                this._enroll = { ...enroll, scans: ev.scan_num ?? enroll.scans + 1 };
            }
            else if (ev.type === "enrollment_done") {
                this._enroll = {
                    kind: "done",
                    userName: enroll.userName,
                    finger: enroll.finger,
                    slot: ev.finger_id,
                };
                this._loadUsers();
            }
            else if (ev.type === "enrollment_failed") {
                this._enroll = { kind: "failed", error: this._t("enrollment_failed_reader") };
            }
        }
        // Reload on any delete so finger list stays current
        if (ev.type === "matched" || ev.type === "unmatched") ;
    }
    // ---- enroll flow --------------------------------------------------------
    _startEnroll(user) {
        this._enroll = { kind: "picking", userId: user.user_id, userName: user.user_name };
    }
    async _pickFinger(finger) {
        const enroll = this._enroll;
        if (enroll.kind !== "picking")
            return;
        this._enroll = {
            kind: "scanning",
            userId: enroll.userId,
            userName: enroll.userName,
            finger,
            scans: 0,
            numScans: 2,
        };
        try {
            await this.hass.callService("fingerprinted", "enroll", {
                ...(this._config.reader ? { reader: this._config.reader } : {}),
                user: enroll.userId,
                finger,
                replace: true,
            });
        }
        catch (e) {
            if (this._enroll.kind === "scanning") {
                this._enroll = { kind: "failed", error: this._errMsg(e) };
            }
        }
    }
    async _cancelEnroll() {
        try {
            await this.hass.callService("fingerprinted", "cancel_enroll", {
                ...(this._config.reader ? { reader: this._config.reader } : {}),
            });
        }
        catch {
            // ignore — reader may not have cancel mapped
        }
        this._enroll = { kind: "idle" };
    }
    // ---- delete flow --------------------------------------------------------
    _askDelete(userId, finger, slot) {
        this._confirmDelete = { userId, finger, slot };
    }
    async _confirmDoDelete() {
        const d = this._confirmDelete;
        if (!d)
            return;
        this._confirmDelete = null;
        try {
            await this.hass.callService("fingerprinted", "delete", {
                ...(this._config.reader ? { reader: this._config.reader } : {}),
                finger_id: d.slot,
            });
            await this._loadUsers();
        }
        catch (e) {
            this._error = this._errMsg(e);
        }
    }
    _askDeleteUser(user) {
        this._confirmDeleteUser = { userId: user.user_id, userName: user.user_name };
    }
    async _confirmDoDeleteUser() {
        const d = this._confirmDeleteUser;
        if (!d)
            return;
        this._confirmDeleteUser = null;
        try {
            await this.hass.callService("fingerprinted", "delete_user", {
                ...(this._config.reader ? { reader: this._config.reader } : {}),
                user: d.userId,
            });
            await this._loadUsers();
        }
        catch (e) {
            this._error = this._errMsg(e);
        }
    }
    // ---- render -------------------------------------------------------------
    render() {
        return b `
      <ha-card>
        <div class="card-header">
          <ha-icon icon="mdi:fingerprint"></ha-icon>
          ${this._readerName}
        </div>
        <div class="card-content">
          ${this._error ? b `<div class="error">${this._error}</div>` : A}
          ${this._renderEnrollOverlay()}
          ${this._renderDeleteConfirm()}
          ${this._renderDeleteUserConfirm()}
          ${this._renderAddUserOverlay()}
          ${(this._users ?? []).length === 0
            ? b `<div class="empty">${this._t("no_users")}</div>`
            : (this._users ?? []).slice().sort((a, b) => a.user_name.localeCompare(b.user_name)).map((u) => this._renderUser(u))}
          <div class="add-user-row">
            <mwc-button @click=${() => this._openAddUser()}>${this._t("add_user")}</mwc-button>
          </div>
        </div>
      </ha-card>
    `;
    }
    _renderUser(user) {
        const fingerMap = new Map(user.fingers.map((f) => [f.finger, f]));
        const leftFingers = LEFT_FINGERS.map((f) => fingerMap.get(f)).filter(Boolean);
        const rightFingers = RIGHT_FINGERS.map((f) => fingerMap.get(f)).filter(Boolean);
        const renderFinger = (fi) => b `
      <div class="finger enrolled">
        <span class="finger-label">${this._finger(fi.finger)}</span>
        <span class="slot">#${fi.finger_id}</span>
        <ha-icon-button .label=${this._t("delete_label")} ?disabled=${user.disabled} @click=${() => this._askDelete(user.user_id, fi.finger, fi.finger_id)}>
          <ha-icon icon="mdi:delete"></ha-icon>
        </ha-icon-button>
      </div>
    `;
        return b `
      <div class="user ${user.disabled ? "disabled" : ""}">
        <div class="user-header">
          <ha-icon icon=${user.person_entity_id ? "mdi:account" : "mdi:account-outline"} class="user-icon"></ha-icon>
          <span class="user-name">${user.user_name}</span>
          ${user.disabled ? A : b `<mwc-button dense @click=${() => this._startEnroll(user)}>${this._t("enroll")}</mwc-button>`}
          <span class="delete-btn">
            <ha-icon-button .label=${this._t("delete_user_label")} @click=${() => this._askDeleteUser(user)}>
              <ha-icon icon="mdi:delete"></ha-icon>
            </ha-icon-button>
          </span>        </div>
        <div class="fingers">
          ${user.fingers.length === 0
            ? b `<div class="no-fingers">${this._t("no_fingers")}</div>`
            : b `
              <div class="fingers-columns">
                <div class="finger-col">${leftFingers.map(renderFinger)}</div>
                <div class="finger-col">${rightFingers.map(renderFinger)}</div>
              </div>
            `}
        </div>
      </div>
    `;
    }
    _renderEnrollOverlay() {
        const e = this._enroll;
        if (e.kind === "idle")
            return A;
        let body = A;
        if (e.kind === "picking") {
            const user = this._users.find((u) => u.user_id === e.userId);
            const enrolled = new Set(user?.fingers.map((f) => f.finger) ?? []);
            const renderBtn = (f) => b `
        <button
          class="finger-btn ${enrolled.has(f) ? "re-enroll" : ""}"
          @click=${() => this._pickFinger(f)}
        >
          ${this._finger(f)}${enrolled.has(f) ? " ✓" : ""}
        </button>
      `;
            body = b `
        <p>${this._t("pick_finger")} <strong>${e.userName}</strong>:</p>
        <div class="finger-pick-columns">
          <div class="finger-col">${LEFT_FINGERS.map(renderBtn)}</div>
          <div class="finger-col">${RIGHT_FINGERS.map(renderBtn)}</div>
        </div>
        <mwc-button @click=${() => (this._enroll = { kind: "idle" })}>${this._t("cancel")}</mwc-button>
      `;
        }
        else if (e.kind === "scanning") {
            const dots = Array.from({ length: e.numScans }, (_, i) => i < e.scans ? "●" : "○").join(" ");
            body = b `
        <p>${this._t("enrolling")} <strong>${this._finger(e.finger)}</strong> ${this._t("for")} <strong>${e.userName}</strong></p>
        <p class="scan-progress">${this._t("place_finger")} ${dots}</p>
        <mwc-button @click=${() => this._cancelEnroll()}>${this._t("cancel")}</mwc-button>
      `;
        }
        else if (e.kind === "done") {
            body = b `
        <p>✓ <strong>${this._finger(e.finger)}</strong> ${this._t("enrolled_slot")} ${e.slot} ${this._t("for")} <strong>${e.userName}</strong>.</p>
        <mwc-button @click=${() => (this._enroll = { kind: "idle" })}>${this._t("close")}</mwc-button>
      `;
        }
        else if (e.kind === "failed") {
            body = b `
        <p class="error">${this._t("enrollment_failed_prefix")} ${e.error}</p>
        <mwc-button @click=${() => (this._enroll = { kind: "idle" })}>${this._t("close")}</mwc-button>
      `;
        }
        return b `<div class="overlay"><div class="dialog">${body}</div></div>`;
    }
    _renderDeleteConfirm() {
        const d = this._confirmDelete;
        if (!d)
            return A;
        return b `
      <div class="overlay">
        <div class="dialog">
          <p>${this._t("delete_finger_confirm")} <strong>${this._finger(d.finger)}</strong> (${this._t("delete_finger_slot")} ${d.slot})?</p>
          <div class="dialog-actions">
            <mwc-button @click=${() => (this._confirmDelete = null)}>${this._t("cancel")}</mwc-button>
            <mwc-button raised @click=${() => this._confirmDoDelete()}>${this._t("delete_finger_confirm")}</mwc-button>
          </div>
        </div>
      </div>
    `;
    }
    _renderDeleteUserConfirm() {
        const d = this._confirmDeleteUser;
        if (!d)
            return A;
        return b `
      <div class="overlay">
        <div class="dialog">
          <p>${this._t("delete_user_confirm")} <strong>${d.userName}</strong> ${this._t("delete_user_all_fingers")}</p>
          <div class="dialog-actions">
            <mwc-button @click=${() => (this._confirmDeleteUser = null)}>${this._t("cancel")}</mwc-button>
            <mwc-button raised @click=${() => this._confirmDoDeleteUser()}>${this._t("delete_finger_confirm")}</mwc-button>
          </div>
        </div>
      </div>
    `;
    }
    _openAddUser() {
        this._addUser = { kind: "menu" };
    }
    async _submitAddUser() {
        const s = this._addUser;
        if (s.kind === "name") {
            const name = s.value.trim();
            if (!name)
                return;
            try {
                await this._hass.callService("fingerprinted", "add_user", {
                    ...(this._config.reader ? { reader: this._config.reader } : {}),
                    name,
                }, undefined, false, true);
                this._addUser = { kind: "idle" };
                await this._loadUsers();
            }
            catch (e) {
                this._error = this._errMsg(e);
                this._addUser = { kind: "idle" };
            }
        }
        else if (s.kind === "person") {
            if (!s.personId)
                return;
            try {
                await this._hass.callService("fingerprinted", "add_user", {
                    ...(this._config.reader ? { reader: this._config.reader } : {}),
                    person_entity_id: s.personId,
                }, undefined, false, true);
                this._addUser = { kind: "idle" };
                await this._loadUsers();
            }
            catch (e) {
                this._error = this._errMsg(e);
                this._addUser = { kind: "idle" };
            }
        }
    }
    _renderAddUserOverlay() {
        const s = this._addUser;
        if (s.kind === "idle")
            return A;
        if (s.kind === "menu") {
            // Get person entities not already linked
            const linkedPersons = new Set(this._users.map((u) => u.person_entity_id).filter(Boolean));
            const persons = Object.values(this._hass?.states ?? {})
                .filter((st) => st.entity_id.startsWith("person.") && !linkedPersons.has(st.entity_id))
                .sort((a, b) => (a.attributes.friendly_name ?? a.entity_id).localeCompare(b.attributes.friendly_name ?? b.entity_id));
            return b `
        <div class="overlay">
          <div class="dialog">
            <p><strong>${this._t("add_user_title")}</strong></p>
            ${persons.length > 0 ? b `
              <p class="add-user-hint">${this._t("link_person_hint")}</p>
              <div class="person-row">
                <select class="person-select" id="person-select">
                  <option value="">${this._t("pick_person")}</option>
                  ${persons.map((p) => b `
                    <option value=${p.entity_id}>
                      ${p.attributes.friendly_name ?? p.entity_id}
                    </option>
                  `)}
                </select>
                <mwc-button @click=${(e) => {
                const sel = e.target
                    .closest(".person-row")
                    .querySelector("select");
                if (!sel.value)
                    return;
                this._addUser = { kind: "person", personId: sel.value };
                this._submitAddUser();
            }}>${this._t("add")}</mwc-button>
              </div>
              <p class="add-user-hint">${this._t("name_hint")}</p>
            ` : b `<p class="add-user-hint">${this._t("name_only_hint")}</p>`}
            <div class="name-row">
              <input
                class="name-input"
                type="text"
                placeholder=${this._t("name_placeholder")}
                @keydown=${(e) => {
                if (e.key === "Enter") {
                    const v = e.target.value;
                    this._addUser = { kind: "name", value: v };
                    this._submitAddUser();
                }
            }}
              />
              <mwc-button @click=${(e) => {
                const input = e.target
                    .closest(".name-row")
                    .querySelector("input");
                this._addUser = { kind: "name", value: input.value };
                this._submitAddUser();
            }}>${this._t("add")}</mwc-button>
            </div>
            <div class="dialog-actions">
              <mwc-button @click=${() => (this._addUser = { kind: "idle" })}>${this._t("cancel")}</mwc-button>
            </div>
          </div>
        </div>
      `;
        }
        // name/person submitting states — show spinner
        return b `
      <div class="overlay">
        <div class="dialog">
          <p>${this._t("adding")}</p>
        </div>
      </div>
    `;
    }
}
FingerprintedCard.styles = i$3 `
    .add-user-row {
      display: flex;
      justify-content: flex-end;
      margin-top: 4px;
    }
    .card-header {
      font-size: var(--ha-card-header-font-size, 1.4em);
      font-weight: var(--ha-card-header-font-weight, 500);
      padding: 16px 16px 8px;
      color: var(--ha-card-header-color, var(--primary-text-color));
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .card-content {
      padding: 0 16px 16px;
      max-height: 70vh;
      overflow-y: auto;
    }
    .error {
      color: var(--error-color);
      margin-bottom: 8px;
    }
    .empty {
      color: var(--secondary-text-color);
    }
    .user {
      margin-bottom: 16px;
    }
    .user.disabled .user-icon,
    .user.disabled .user-name,
    .user.disabled .fingers {
      opacity: 0.4;
    }
    .user-header {
      display: flex;
      align-items: center;
      gap: 4px;
      justify-content: space-between;
      margin-bottom: 4px;
    }
    .user-icon {
      --mdc-icon-size: 1.2em;
      flex-shrink: 0;
    }
    .user-name {
      flex: 1;
      font-weight: bold;
      font-size: 1.05em;
    }
    .fingers {
      /* columns handled by .fingers-columns inside */
    }
    .fingers-columns,
    .finger-pick-columns {
      display: flex;
      gap: 8px;
    }
    .finger-pick-columns {
      margin: 12px 0;
    }
    .finger-col {
      flex: 1;
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .finger {
      display: flex;
      align-items: center;
      gap: 4px;
      padding: 4px 8px;
      border-radius: 6px;
      background: var(--secondary-background-color);
      font-size: 0.85em;
      min-height: 36px;
    }
    .no-fingers {
      color: var(--secondary-text-color);
      font-size: 0.85em;
      padding: 4px 8px;
    }
    .finger.enrolled {      background: var(--success-color, #4caf50);
      color: var(--text-primary-color, #fff);
    }
    .finger-label {
      flex: 1;
    }
    .slot {
      opacity: 0.75;
      font-size: 0.8em;
    }
    .overlay {
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.5);
      display: flex;
      align-items: center;
      justify-content: center;
      z-index: 999;
    }
    .dialog {
      background: var(--card-background-color);
      border-radius: 12px;
      padding: 24px;
      max-width: 360px;
      width: 90%;
    }
    .finger-btn {
      padding: 8px;
      border-radius: 6px;
      border: 1px solid var(--divider-color);
      background: var(--secondary-background-color);
      cursor: pointer;
      font-size: 0.85em;
    }
    .finger-btn.re-enroll {
      background: var(--success-color, #4caf50);
      color: var(--text-primary-color, #fff);
      border-color: var(--success-color, #4caf50);
    }
    .scan-progress {
      font-size: 1.4em;
      text-align: center;
      letter-spacing: 4px;
    }
    .dialog-actions {
      display: flex;
      justify-content: flex-end;
      gap: 8px;
    }
    .add-user-hint {
      margin: 8px 0 4px;
      color: var(--secondary-text-color);
      font-size: 0.85em;
    }
    .person-row {
      display: flex;
      gap: 8px;
      align-items: center;
      margin-bottom: 8px;
    }
    .person-select {
      flex: 1;
      padding: 8px;
      border-radius: 6px;
      border: 1px solid var(--divider-color);
      background: var(--secondary-background-color);
      color: var(--primary-text-color);
      font-size: 0.95em;
    }
    .name-row {
      display: flex;
      gap: 8px;
      align-items: center;
      margin-top: 4px;
    }
    .name-input {
      flex: 1;
      padding: 8px;
      border-radius: 6px;
      border: 1px solid var(--divider-color);
      background: var(--secondary-background-color);
      color: var(--primary-text-color);
      font-size: 0.95em;
    }
  `;
__decorate([
    n({ attribute: false })
], FingerprintedCard.prototype, "hass", null);
__decorate([
    r()
], FingerprintedCard.prototype, "_config", void 0);
__decorate([
    r()
], FingerprintedCard.prototype, "_users", void 0);
__decorate([
    r()
], FingerprintedCard.prototype, "_readerName", void 0);
__decorate([
    r()
], FingerprintedCard.prototype, "_entryId", void 0);
__decorate([
    r()
], FingerprintedCard.prototype, "_enroll", void 0);
__decorate([
    r()
], FingerprintedCard.prototype, "_confirmDelete", void 0);
__decorate([
    r()
], FingerprintedCard.prototype, "_confirmDeleteUser", void 0);
__decorate([
    r()
], FingerprintedCard.prototype, "_addUser", void 0);
__decorate([
    r()
], FingerprintedCard.prototype, "_error", void 0);
customElements.define("fingerprinted-card", FingerprintedCard);
// ---- card editor ------------------------------------------------------------
class FingerprintedCardEditor extends i {
    constructor() {
        super(...arguments);
        this._config = {};
    }
    setConfig(config) {
        this._config = config;
    }
    _valueChanged(e) {
        const value = e.target.value;
        this.dispatchEvent(new CustomEvent("config-changed", {
            detail: { config: { ...this._config, reader: value || undefined } },
            bubbles: true,
            composed: true,
        }));
    }
    render() {
        const lang = (this.hass?.language ?? "en").startsWith("fr")
            ? "fr"
            : (this.hass?.language ?? "en").startsWith("de")
                ? "de"
                : "en";
        const label = {
            en: "Reader device (optional with a single reader)",
            fr: "Lecteur (facultatif s'il n'y a qu'un seul lecteur)",
            de: "Lesegerät (optional bei einem einzelnen Lesegerät)",
        };
        return b `
      <div class="editor">
        <p class="hint">${label[lang]}</p>
        <ha-device-picker
          .hass=${this.hass}
          .value=${this._config.reader ?? ""}
          .label=${label[lang]}
          .deviceFilter=${(device) => (device.identifiers ?? []).some(([domain]) => domain === "fingerprinted") &&
            device.model === "Fingerprint reader"}
          @value-changed=${this._valueChanged}
        ></ha-device-picker>
      </div>
    `;
    }
}
FingerprintedCardEditor.styles = i$3 `
    .editor { padding: 16px; }
    .hint { color: var(--secondary-text-color); font-size: 0.85em; margin: 0 0 8px; }
  `;
__decorate([
    n({ attribute: false })
], FingerprintedCardEditor.prototype, "hass", void 0);
__decorate([
    r()
], FingerprintedCardEditor.prototype, "_config", void 0);
customElements.define("fingerprinted-card-editor", FingerprintedCardEditor);
// Tell HA about the card for the card picker
(_a = window)["customCards"] ?? (_a["customCards"] = []);
(window["customCards"]).push({
    type: "fingerprinted-card",
    name: "Fingerprinted",
    description: "Manage fingerprint users and enrollment",
});
