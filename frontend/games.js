"use strict";
const GAME_DATA={
 crossword:{name:"كلمات متقاطعة",icon:"🧩",description:"أكمل الكلمات الأفقية والرأسية من خلال التلميحات.",start:crossword},
 categories:{name:"اسم حيوان جماد",icon:"📝",description:"اكتب كلمة لكل فئة تبدأ بالحرف المختار.",start:categories},
 "fast-category":{name:"فئة السريع",icon:"⚡",description:"اذكر أكبر عدد من العناصر التي تنتمي إلى الفئة قبل انتهاء الوقت.",start:fastCategory},
 "word-chain":{name:"سلسلة الكلمات",icon:"🔗",description:"اكتب كلمة تبدأ بآخر حرف من الكلمة السابقة.",start:wordChain},
 "guess-description":{name:"خمّن من الوصف",icon:"🔍",description:"اقرأ التلميحات واكتشف الكلمة المقصودة.",start:guessDescription},
 "letter-battle":{name:"معركة الحروف",icon:"🔤",description:"تحدَّ نفسك في إيجاد كلمات تبدأ بالحرف المطلوب.",start:letterBattle},
 "quick-rounds":{name:"الجولات السريعة",icon:"🏁",description:"خمسة تحديات قصيرة ومتنوعة في جولة واحدة.",start:quickRounds}
};
const $=id=>document.getElementById(id);
const area=$("gameArea");
const params=new URLSearchParams(location.search);
const slug=params.get("game");
const game=GAME_DATA[slug];
let activeTimer=null;
function clearTimer(){if(activeTimer){clearInterval(activeTimer);activeTimer=null;}}
function heading(){if(!game){$("gameTitle").textContent="اللعبة غير موجودة";$("gameDescription").textContent="اختر لعبة من الصفحة الرئيسية.";return false;}$("gameIcon").textContent=game.icon;$("gameTitle").textContent=game.name;$("gameDescription").textContent=game.description;return true;}
function button(label,fn,secondary=false){const b=document.createElement("button");b.type="button";b.className="trivia-button"+(secondary?" secondary":"");b.textContent=label;b.addEventListener("click",fn);return b;}
function panel(title,description){area.replaceChildren();const h=document.createElement("h2");h.className="game-prompt";h.textContent=title;const p=document.createElement("p");p.className="game-help";p.textContent=description;area.append(h,p);}
function finish(message,score){clearTimer();const box=document.createElement("div");box.className="game-finish";const h=document.createElement("h2");h.textContent="انتهى التحدي!";const s=document.createElement("div");s.className="game-finish-score";s.textContent=String(score);const p=document.createElement("p");p.textContent=message+" — نتيجة تجريبية بلا نقاط رسمية.";box.append(h,s,p,button("العب مرة أخرى",()=>startGame()));area.replaceChildren(box);}
function startGame(){clearTimer();if(!heading())return;game.start();}
function countdown(seconds,onEnd){let left=seconds;const timer=document.createElement("div");timer.className="game-timer";timer.textContent="الوقت المتبقي: "+left+" ثانية";area.append(timer);activeTimer=setInterval(()=>{left--;timer.textContent="الوقت المتبقي: "+left+" ثانية";if(left<=0){clearTimer();onEnd();}},1000);return timer;}
function makeInput(placeholder){const input=document.createElement("input");input.className="game-input";input.placeholder=placeholder;input.autocomplete="off";return input;}
function makeTextarea(placeholder){const input=document.createElement("textarea");input.className="game-textarea";input.placeholder=placeholder;input.rows=3;return input;}
function crossword(){
 panel("أكمل شبكة الكلمات","اكتب الحروف في الخانات، ثم تحقق من الكلمات الأفقية والرأسية.");
 const layout=[["#","a","b","c"],["#","d","#","e"],["#","f","g","h"]];
 const cells={};const grid=document.createElement("div");grid.className="crossword-grid";
 layout.forEach((row,r)=>row.forEach((value,c)=>{const cell=document.createElement(value==="#"?"span":"input");if(value==="#"){cell.className="crossword-cell blocked";}else{cell.className="crossword-cell";cell.maxLength=1;cell.dataset.cell=value;cell.setAttribute("aria-label","حرف "+value);cells[value]=cell;cell.addEventListener("input",()=>{cell.value=cell.value.slice(-1);});}grid.append(cell);}));
 const clues=document.createElement("div");clues.className="game-clues";clues.innerHTML="<strong>أفقي:</strong><p>1. نراه في السماء ليلاً (3 حروف)</p><p>2. نستخدمه لإضافة النكهة للطعام (3 حروف)</p><strong>رأسي:</strong><p>3. نكتب به على الورق (3 حروف)</p><p>4. يتحرك في الهواء (3 حروف)</p>";
 const feedback=document.createElement("p");feedback.className="game-feedback";
 const check=button("تحقق من الحل",()=>{const words=[["a","b","c","قمر"],["f","g","h","ملح"],["a","d","f","قلم"],["c","e","h","ريح"]];let correct=0;words.forEach(([x,y,z,answer])=>{const value=[cells[x].value,cells[y].value,cells[z].value].join("");if(value===answer)correct++;});feedback.textContent=correct===4?"أحسنت! أكملت الشبكة بنجاح.":"أصبت "+correct+" من 4 كلمات. راجع التلميحات وحاول مجدداً.";if(correct===4)check.disabled=true;});
 area.append(grid,clues,feedback,check);
}
function categories(){
 const letters=["أ","ب","ت","ج","د","ر","س","ع","ف","ك","م","ن"];
 const letter=letters[Math.floor(Math.random()*letters.length)];
 panel("الحرف المختار: "+letter,"اكتب إجابة تبدأ بالحرف في كل فئة. لديك 60 ثانية.");
 const labels=["اسم حيوان","اسم نبات","اسم جماد","اسم بلد"];
 const inputs=[];
 labels.forEach(label=>{const wrap=document.createElement("label");wrap.className="game-field";wrap.textContent=label;const input=makeInput("كلمة تبدأ بحرف "+letter);wrap.append(input);inputs.push(input);area.append(wrap);});
 const result=document.createElement("p");result.className="game-feedback";const submit=button("اعتماد الإجابات",()=>{clearTimer();const answers=inputs.map(i=>i.value.trim());const count=answers.filter(v=>v.startsWith(letter)).length;result.textContent="لديك "+count+" إجابات تبدأ بالحرف الصحيح من أصل 4. في النسخة القادمة سيُضاف قاموس للتحقق من صحة الكلمات.";submit.disabled=true;});
 area.append(result,submit);countdown(60,()=>submit.click());
}
const fastPrompts=["اذكر أسماء حيوانات","اذكر أشياء نجدها في المدرسة","اذكر فواكه","اذكر مدناً عربية","اذكر وسائل مواصلات"];
function fastCategory(){
 const prompt=fastPrompts[Math.floor(Math.random()*fastPrompts.length)];
 panel(prompt,"اكتب أكبر عدد ممكن، وافصل بين الإجابات بفاصلة أو سطر جديد. أمامك 30 ثانية.");
 const input=makeTextarea("اكتب إجاباتك هنا...");area.append(input);const result=document.createElement("p");result.className="game-feedback";const submit=button("انتهيت",()=>{clearTimer();const values=input.value.split(/[،,\n]+/).map(v=>v.trim()).filter(Boolean);const unique=new Set(values);result.textContent="كتبت "+unique.size+" إجابة مختلفة. التحقق من انتماء الإجابات للفئة سيُضاف في مرحلة الخادم.";submit.disabled=true;});area.append(result,submit);countdown(30,()=>submit.click());
}
const wordBank=["كتاب","باب","بحر","رمان","نهر","ربيع","عين","نجم","مطر","رسم","مدينة","ة"];
function wordChain(){
 let previous="كتاب",round=0;const used=new Set([previous]);panel("سلسلة الكلمات","ابدأ بكلمة تنتهي بآخر حرف من الكلمة السابقة. العب 5 جولات.");
 const current=document.createElement("div");current.className="word-chain-current";current.textContent=previous;
 const hint=document.createElement("p");hint.className="game-help";hint.textContent="اكتب كلمة تبدأ بحرف: ب";
 const input=makeInput("كلمتك...");
 const feedback=document.createElement("p");feedback.className="game-feedback";
 const submit=button("إرسال الكلمة",()=>{const value=input.value.trim();if(!value.startsWith(previous.slice(-1))){feedback.textContent="يجب أن تبدأ كلمتك بحرف "+previous.slice(-1);return;}if(used.has(value)){feedback.textContent="هذه الكلمة استُخدمت من قبل.";return;}used.add(value);round++;const next=wordBank.find(w=>w.startsWith(value.slice(-1))&&!used.has(w));if(next)used.add(next);if(round>=5){finish("أكملت خمس وصلات في سلسلة الكلمات.",round);return;}if(!next){feedback.textContent="لم أجد كلمة مناسبة للرد. جرب كلمة أخرى.";used.delete(value);round--;return;}previous=next;current.textContent="كلمة المنصة: "+next;hint.textContent="دورك الآن: كلمة تبدأ بحرف "+next.slice(-1);input.value="";feedback.textContent="رائع! واصل السلسلة.";});
 area.append(current,hint,input,feedback,submit);
}
const riddles=[
 {q:"أنا أكبر كوكب في المجموعة الشمسية، فمن أنا؟",a:["المريخ","المشتري","الزهرة","عطارد"],correct:1,clue:"لدي عاصفة حمراء ضخمة."},
 {q:"أحمل بيتي على ظهري وأتحرك ببطء، فمن أنا؟",a:["الأرنب","السلحفاة","الحصان","الثعلب"],correct:1,clue:"أعيش على اليابسة وقد أعيش في الماء."},
 {q:"له أسنان ولا يعض، ما هو؟",a:["المشط","المنشار","المفتاح","القلم"],correct:0,clue:"نستخدمه لترتيب الشعر."},
 {q:"ما الشيء الذي يكتب ولا يقرأ؟",a:["الكتاب","القلم","الطالب","الدفتر"],correct:1,clue:"نمسكه بأيدينا ونكتب به."}
];
function guessDescription(){
 let index=0,score=0;panel("خمّن من الوصف","اختر الإجابة الصحيحة من بين الخيارات.");
 function show(){const item=riddles[index];const q=document.createElement("h3");q.className="game-prompt";q.textContent=item.q;const options=document.createElement("div");options.className="game-options";item.a.forEach((answer,i)=>options.append(button(answer,()=>{if(i===item.correct)score++;feedback.textContent=i===item.correct?"إجابة صحيحة!":"ليست صحيحة. تلميح: "+item.clue;[...options.children].forEach(b=>b.disabled=true);next.hidden=false;} ,true)));const feedback=document.createElement("p");feedback.className="game-feedback";const next=button(index===riddles.length-1?"عرض النتيجة":"السؤال التالي",()=>{index++;if(index===riddles.length){finish("أجبت إجابة صحيحة عن "+score+" من "+riddles.length+" أسئلة.",score);return;}show();});next.hidden=true;area.replaceChildren(q,options,feedback,next);}
 show();
}
function letterBattle(){
 const letter=["م","س","ع","ك","ب","ن"][Math.floor(Math.random()*6)];panel("معركة الحروف: "+letter,"اكتب خمس كلمات مختلفة تبدأ بالحرف المحدد. لديك 40 ثانية.");
 const input=makeTextarea("اكتب كلمة في كل سطر...");area.append(input);const feedback=document.createElement("p");feedback.className="game-feedback";const submit=button("إرسال التحدي",()=>{clearTimer();const words=input.value.split(/[،,\n]+/).map(w=>w.trim()).filter(Boolean);const valid=words.filter(w=>w.startsWith(letter));const unique=new Set(valid);feedback.textContent="الكلمات المطابقة للحرف: "+unique.size+". سيتم إضافة التحقق المعجمي في الخادم لاحقاً.";submit.disabled=true;});area.append(feedback,submit);countdown(40,()=>submit.click());
}
function quickRounds(){
 const prompts=[{q:"اذكر فاكهة لونها أحمر.",a:["تفاح","فراولة","كرز","رمان","بطيخ"]},{q:"ما عاصمة مصر؟",a:["القاهرة"]},{q:"اذكر حيواناً يبدأ بحرف ف.",a:["فيل","فهد","فأر","فقمة"]},{q:"كم عدد أيام الأسبوع؟",a:["7","سبعة"]},{q:"ما الكوكب الذي نعيش عليه؟",a:["الأرض"]}];
 let index=0,score=0;panel("الجولة 1 من 5","أجب عن التحديات الخمسة القصيرة.");
 function show(){const item=prompts[index];const q=document.createElement("h3");q.className="game-prompt";q.textContent=item.q;const input=makeInput("اكتب إجابتك...");const feedback=document.createElement("p");feedback.className="game-feedback";const next=button(index===4?"إنهاء الجولة":"التالي",()=>{const answer=input.value.trim().toLowerCase();if(item.a.some(a=>a.toLowerCase()===answer))score++;index++;if(index===prompts.length){finish("إجابات صحيحة: "+score+" من 5.",score);return;}show();});area.replaceChildren(q,input,feedback,next);}
 show();
}
$("restartGame").addEventListener("click",startGame);
startGame();
