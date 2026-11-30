const questions = [
 {q:"ما عاصمة جمهورية مصر العربية؟",a:["الإسكندرية","القاهرة","الأقصر","أسوان"],c:1},
 {q:"كم عدد قارات العالم؟",a:["خمس قارات","ست قارات","سبع قارات","ثماني قارات"],c:2},
 {q:"ما الكوكب المعروف بالكوكب الأحمر؟",a:["الزهرة","المريخ","زحل","عطارد"],c:1},
 {q:"ما أكبر محيط على سطح الأرض؟",a:["المحيط الأطلسي","المحيط الهندي","المحيط المتجمد","المحيط الهادئ"],c:3},
 {q:"كم عدد أضلاع الشكل السداسي؟",a:["خمسة","ستة","سبعة","ثمانية"],c:1},
 {q:"ما الحيوان المعروف بلقب سفينة الصحراء؟",a:["الحصان","الفيل","الجمل","الغزال"],c:2},
 {q:"ما اللغة الرسمية في البرازيل؟",a:["الإسبانية","البرتغالية","الفرنسية","الإنجليزية"],c:1},
 {q:"أي عضو يضخ الدم في جسم الإنسان؟",a:["الرئة","الكبد","القلب","الكلى"],c:2},
 {q:"ما ناتج 9 × 7؟",a:["56","63","72","69"],c:1},
 {q:"في أي اتجاه تشرق الشمس؟",a:["الغرب","الشمال","الجنوب","الشرق"],c:3}
];
const letters=["أ","ب","ج","د"];
let order=[],index=0,score=0,timeLeft=15,timer=null,locked=false,finished=false;
const el=id=>document.getElementById(id);
function shuffledQuestions(){const list=[...questions];for(let i=list.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[list[i],list[j]]=[list[j],list[i]];}return list;}
function startGame(){clearInterval(timer);order=shuffledQuestions();index=0;score=0;finished=false;el("quizArea").classList.remove("hidden");el("resultArea").classList.add("hidden");showQuestion();}
function showQuestion(){
 locked=false;timeLeft=15;const item=order[index];
 el("questionCounter").textContent="السؤال "+(index+1)+" من "+order.length;
 el("scoreCounter").textContent="النقاط: "+score;
 el("progressBar").style.width=(index/order.length*100)+"%";
 el("questionText").textContent=item.q;el("answerFeedback").textContent="";el("answerFeedback").className="answer-feedback";
 el("nextButton").disabled=true;el("nextButton").textContent=index===order.length-1?"عرض النتيجة":"السؤال التالي";
 const list=el("answersList");list.replaceChildren();
 item.a.forEach((answer,i)=>{const button=document.createElement("button");button.type="button";button.className="answer-option";const letter=document.createElement("span");letter.className="answer-letter";letter.textContent=letters[i];const text=document.createElement("span");text.textContent=answer;button.append(letter,text);button.addEventListener("click",()=>chooseAnswer(i));list.append(button);});
 updateTimer();timer=setInterval(()=>{timeLeft--;updateTimer();if(timeLeft<=0){clearInterval(timer);chooseAnswer(-1);}},1000);
}
function updateTimer(){el("timerValue").textContent=timeLeft;el("timerValue").classList.toggle("urgent",timeLeft<=5);}
function chooseAnswer(choice){
 if(locked||finished)return;locked=true;clearInterval(timer);
 const item=order[index],buttons=[...el("answersList").querySelectorAll("button")];
 buttons.forEach((button,i)=>{button.disabled=true;if(i===item.c)button.classList.add("correct");if(i===choice&&choice!==item.c)button.classList.add("wrong");});
 if(choice===item.c){score++;el("answerFeedback").textContent="إجابة صحيحة! أحسنت 🎉";el("answerFeedback").classList.add("good");}
 else{el("answerFeedback").textContent=choice===-1?"انتهى الوقت! الإجابة الصحيحة: "+item.a[item.c]:"إجابة غير صحيحة. الإجابة الصحيحة: "+item.a[item.c];el("answerFeedback").classList.add("bad");}
 el("scoreCounter").textContent="النقاط: "+score;el("nextButton").disabled=false;
}
function nextQuestion(){if(!locked)return;if(index<order.length-1){index++;showQuestion();}else showResult();}
function showResult(){clearInterval(timer);finished=true;el("quizArea").classList.add("hidden");el("resultArea").classList.remove("hidden");el("progressBar").style.width="100%";el("finalScore").textContent=score+" / "+order.length;el("resultMessage").textContent=score>=8?"ممتاز! معلوماتك رائعة 🌟":score>=5?"أداء جيد! واصل التحدي 👏":"لا بأس، حاول مرة أخرى وستتحسن 💪";}
el("nextButton").addEventListener("click",nextQuestion);
el("quitButton").addEventListener("click",()=>{if(confirm("هل تريد إنهاء الجولة وعرض نتيجتك الحالية؟"))showResult();});
el("restartButton").addEventListener("click",startGame);
startGame();
