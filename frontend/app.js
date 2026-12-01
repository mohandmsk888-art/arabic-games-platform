const fallbackGames=[
 {slug:"trivia",name_ar:"بنك المعلومات",description_ar:"اختبر معلوماتك في أسئلة متنوعة.",icon:"🧠"},
 {slug:"crossword",name_ar:"كلمات متقاطعة",description_ar:"فكّر واربط الحروف لتصل إلى الحل.",icon:"🧩"},
 {slug:"categories",name_ar:"اسم حيوان جماد",description_ar:"تحدَّ أصدقاءك في سباق الكلمات.",icon:"📝"},
 {slug:"fast-category",name_ar:"فئة السريع",description_ar:"أجب بسرعة قبل انتهاء الوقت.",icon:"⚡"},
 {slug:"word-chain",name_ar:"سلسلة الكلمات",description_ar:"واصل السلسلة بكلمة تبدأ بالحرف المطلوب.",icon:"🔗"},
 {slug:"guess-description",name_ar:"خمّن من الوصف",description_ar:"اقرأ التلميحات واكتشف الإجابة.",icon:"🔍"},
 {slug:"letter-battle",name_ar:"معركة الحروف",description_ar:"واجه منافسيك في تحديات الحروف.",icon:"🔤"},
 {slug:"quick-rounds",name_ar:"الجولات السريعة",description_ar:"جولات قصيرة مليئة بالحماس.",icon:"🏁"}
];
const icons=Object.fromEntries(fallbackGames.map(g=>[g.slug,g.icon]));
const grid=document.getElementById("gamesGrid");
const dialog=document.getElementById("gameDialog");
function renderGames(games){
 grid.replaceChildren();
 document.getElementById("gamesCount").textContent=games.length+" ألعاب";
 games.forEach(game=>{
  const card=document.createElement("button");card.type="button";card.className="game-card";
  const icon=document.createElement("span");icon.className="game-icon";icon.textContent=icons[game.slug]||"🎮";
  const title=document.createElement("strong");title.textContent=game.name_ar;
  const description=document.createElement("p");description.textContent=game.description_ar||"استعد لتحدٍ ممتع مع أصدقائك.";
  const arrow=document.createElement("span");arrow.className="card-arrow";arrow.textContent="التفاصيل ←";
  card.append(icon,title,description,arrow);
  card.addEventListener("click",()=>{if(game.slug==="trivia"){window.location.href="/static/trivia.html";return;}document.getElementById("dialogIcon").textContent=icons[game.slug]||"🎮";document.getElementById("dialogTitle").textContent=game.name_ar;document.getElementById("dialogDescription").textContent="هذه اللعبة ضمن خطة التطوير، وسيتم تجهيزها للعمل مباشرة من الموقع.";dialog.showModal();});
  grid.append(card);
 });
}
renderGames(fallbackGames);
fetch("/api/games").then(r=>{if(!r.ok)throw new Error("API unavailable");return r.json();}).then(data=>{if(Array.isArray(data.games)&&data.games.length)renderGames(data.games);}).catch(()=>{});
document.getElementById("dialogClose").addEventListener("click",()=>dialog.close());
document.getElementById("dialogAction").addEventListener("click",()=>dialog.close());
dialog.addEventListener("click",event=>{if(event.target===dialog)dialog.close();});
document.getElementById("profileButton").addEventListener("click",()=>{
 document.getElementById("dialogIcon").textContent="👤";
 document.getElementById("dialogTitle").textContent="حسابك في المنصة";
 document.getElementById("dialogDescription").textContent="يمكنك تصفح الموقع من المتصفح دون تيليجرام. تسجيل الحسابات وحفظ النقاط قيد التجهيز، ولن تُحتسب نقاط رسمية قبل تفعيل الحساب.";
 dialog.showModal();
});
if("serviceWorker" in navigator){window.addEventListener("load",()=>navigator.serviceWorker.register("/static/sw.js").catch(()=>{}));}
