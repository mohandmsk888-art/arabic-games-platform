const letters=["أ","ب","ج","د"];
let order=[],index=0,score=0,timeLeft=15,timer=null,locked=false,finished=false;
const el=id=>document.getElementById(id);

function shuffle(list){
 const result=[...list];
 for(let i=result.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[result[i],result[j]]=[result[j],result[i]];}
 return result;
}

async function startGame(){
 clearInterval(timer);
 el("quizArea").classList.remove("hidden");
 el("resultArea").classList.add("hidden");
 el("questionText").textContent="جارٍ تحميل الأسئلة...";
 el("answersList").replaceChildren();
 el("nextButton").disabled=true;
 try{
  const response=await fetch("/api/trivia/questions?limit=10",{cache:"no-store"});
  if(!response.ok)throw new Error("questions request failed");
  const payload=await response.json();
  if(!payload.questions||payload.questions.length===0)throw new Error("no published questions");
  order=payload.questions.map(item=>{
   const options=shuffle(item.options.map((text,originalIndex)=>({text,correct:originalIndex===item.correct_option})));
   return {q:item.question_text,a:options.map(option=>option.text),c:options.findIndex(option=>option.correct),explanation:item.explanation||""};
  });
  index=0;score=0;finished=false;showQuestion();
 }catch(error){
  el("questionText").textContent="تعذر تحميل الأسئلة حالياً. تأكد من اتصال الخادم بقاعدة البيانات ثم أعد المحاولة.";
  el("answerFeedback").textContent="";
  el("nextButton").disabled=true;
  el("restartButton").textContent="إعادة المحاولة";
  el("resultArea").classList.remove("hidden");
  el("quizArea").classList.add("hidden");
  el("finalScore").textContent="—";
  el("resultMessage").textContent="لم نتمكن من بدء الجولة.";
 }
}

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
 if(choice===item.c){score++;el("answerFeedback").textContent="إجابة صحيحة! أحسنت 🎉"+(item.explanation?" "+item.explanation:"");el("answerFeedback").classList.add("good");}
 else{el("answerFeedback").textContent=(choice===-1?"انتهى الوقت! ":"إجابة غير صحيحة. ")+"الإجابة الصحيحة: "+item.a[item.c]+(item.explanation?" — "+item.explanation:"");el("answerFeedback").classList.add("bad");}
 el("scoreCounter").textContent="النقاط: "+score;el("nextButton").disabled=false;
}

function nextQuestion(){if(!locked)return;if(index<order.length-1){index++;showQuestion();}else showResult();}

function showResult(){
 clearInterval(timer);finished=true;el("quizArea").classList.add("hidden");el("resultArea").classList.remove("hidden");
 el("progressBar").style.width="100%";el("finalScore").textContent=score+" / "+order.length;
 el("resultMessage").textContent=score>=8?"ممتاز! معلوماتك رائعة 🌟":score>=5?"أداء جيد! واصل التحدي 👏":"لا بأس، حاول مرة أخرى وستتحسن 💪";
 el("restartButton").textContent="العب مرة أخرى";
}

el("nextButton").addEventListener("click",nextQuestion);
el("quitButton").addEventListener("click",()=>{if(confirm("هل تريد إنهاء الجولة وعرض نتيجتك الحالية؟"))showResult();});
el("restartButton").addEventListener("click",startGame);
startGame();
