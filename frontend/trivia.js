const letters=["أ","ب","ج","د"];
let order=[],index=0,score=0,timeLeft=15,timer=null,locked=false,finished=false,sessionId=null,practiceToken="";
const el=id=>document.getElementById(id);
function shuffle(list){const result=[...list];for(let i=result.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[result[i],result[j]]=[result[j],result[i]];}return result;}
function headers(){return {"Content-Type":"application/json","X-Practice-Token":practiceToken};}
async function errorFrom(response){let message="حدث خطأ غير متوقع.";try{message=(await response.json()).detail||message;}catch{}return new Error(message);}
async function startGame(){
 clearInterval(timer);el("quizArea").classList.remove("hidden");el("resultArea").classList.add("hidden");el("questionText").textContent="جارٍ تجهيز جولة التدريب...";el("answersList").replaceChildren();el("nextButton").disabled=true;
 try{
  const response=await fetch("/api/trivia/practice/rounds",{method:"POST",cache:"no-store"});
  if(!response.ok)throw await errorFrom(response);
  const payload=await response.json();
  if(!payload.questions||!payload.questions.length)throw new Error("لا توجد أسئلة متاحة حالياً.");
  sessionId=payload.session_id;practiceToken=payload.access_token;
  order=payload.questions.map(q=>({id:q.id,q:q.question_text,a:shuffle(q.options.map((text,originalIndex)=>({text,originalIndex})))}));
  index=0;score=0;finished=false;showQuestion();
 }catch(error){clearInterval(timer);el("quizArea").classList.add("hidden");el("resultArea").classList.remove("hidden");el("finalScore").textContent="—";el("resultMessage").textContent=error.message;el("resultLabel").textContent="تعذر بدء الجولة";el("restartButton").textContent="إعادة المحاولة";}
}
function showQuestion(){
 locked=false;timeLeft=15;const item=order[index];el("questionCounter").textContent="السؤال "+(index+1)+" من "+order.length;el("scoreCounter").textContent="الإجابات الصحيحة: "+score;el("progressBar").style.width=(index/order.length*100)+"%";el("questionText").textContent=item.q;el("answerFeedback").textContent="";el("answerFeedback").className="answer-feedback";el("nextButton").disabled=true;el("nextButton").textContent=index===order.length-1?"عرض النتيجة":"السؤال التالي";
 const list=el("answersList");list.replaceChildren();item.a.forEach((answer,i)=>{const b=document.createElement("button");b.type="button";b.className="answer-option";const letter=document.createElement("span");letter.className="answer-letter";letter.textContent=letters[i];const text=document.createElement("span");text.textContent=answer.text;b.append(letter,text);b.addEventListener("click",()=>chooseAnswer(i));list.append(b);});updateTimer();timer=setInterval(()=>{timeLeft--;updateTimer();if(timeLeft<=0){clearInterval(timer);chooseAnswer(null);}},1000);
}
function updateTimer(){el("timerValue").textContent=timeLeft;el("timerValue").classList.toggle("urgent",timeLeft<=5);}
async function chooseAnswer(choice){
 if(locked||finished)return;locked=true;clearInterval(timer);const item=order[index],buttons=[...el("answersList").querySelectorAll("button")];buttons.forEach(b=>b.disabled=true);el("answerFeedback").textContent="جارٍ تصحيح الإجابة...";
 try{
  const response=await fetch("/api/trivia/practice/rounds/"+sessionId+"/answer",{method:"POST",headers:headers(),body:JSON.stringify({question_id:item.id,selected_option:choice===null?null:item.a[choice].originalIndex}),cache:"no-store"});
  if(!response.ok)throw await errorFrom(response);const result=await response.json();score=result.score;
  const correctDisplayIndex=item.a.findIndex(option=>option.originalIndex===result.correct_option);buttons.forEach((b,i)=>{if(i===correctDisplayIndex)b.classList.add("correct");if(i===choice&&i!==correctDisplayIndex)b.classList.add("wrong");});
  if(result.correct){el("answerFeedback").textContent="إجابة صحيحة! أحسنت 🎉"+(result.explanation?" "+result.explanation:"");el("answerFeedback").classList.add("good");}
  else{el("answerFeedback").textContent=(choice===null?"انتهى الوقت! ":"إجابة غير صحيحة. ")+"الإجابة الصحيحة: "+result.correct_answer+(result.explanation?" — "+result.explanation:"");el("answerFeedback").classList.add("bad");}
  el("scoreCounter").textContent="الإجابات الصحيحة: "+score;el("nextButton").disabled=false;
 }catch(error){locked=false;el("answerFeedback").textContent=error.message+" يمكنك المحاولة مرة أخرى.";el("answerFeedback").className="answer-feedback bad";buttons.forEach(b=>b.disabled=false);}
}
function nextQuestion(){if(!locked)return;if(index<order.length-1){index++;showQuestion();}else showResult();}
async function finishEarly(){if(finished)return;clearInterval(timer);try{const response=await fetch("/api/trivia/practice/rounds/"+sessionId+"/finish",{method:"POST",headers:headers(),cache:"no-store"});if(!response.ok)throw await errorFrom(response);const result=await response.json();score=result.score;showResult();}catch(error){el("answerFeedback").textContent=error.message;el("answerFeedback").className="answer-feedback bad";}}
function showResult(){clearInterval(timer);finished=true;el("quizArea").classList.add("hidden");el("resultArea").classList.remove("hidden");el("progressBar").style.width="100%";el("finalScore").textContent=score+" / "+order.length;el("resultLabel").textContent="نتيجة تدريبية — لم تُضف نقاط رسمية";el("resultMessage").textContent=score>=8?"ممتاز! معلوماتك رائعة 🌟":score>=5?"أداء جيد! واصل التحدي 👏":"لا بأس، حاول مرة أخرى وستتحسن 💪";el("restartButton").textContent="العب مرة أخرى";}
el("nextButton").addEventListener("click",nextQuestion);el("quitButton").addEventListener("click",()=>{if(confirm("هل تريد إنهاء جولة التدريب؟"))finishEarly();});el("restartButton").addEventListener("click",startGame);startGame();
