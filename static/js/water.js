document.getElementById("waterForm").addEventListener("submit",function(e){

e.preventDefault();

const ph=parseFloat(document.getElementById("ph").value);

const tds=parseFloat(document.getElementById("tds").value);

const turbidity=parseFloat(document.getElementById("turbidity").value);

const chlorine=parseFloat(document.getElementById("chlorine").value);

let score=100;

if(ph<6.5 || ph>8.5) score-=25;

if(tds>500) score-=25;

if(turbidity>5) score-=25;

if(chlorine>4) score-=25;

document.getElementById("score").innerHTML=score+" /100";

if(score>=75){

document.getElementById("waterStatus").innerHTML="🟢 SAFE";

document.getElementById("waterStatus").style.color="green";

document.getElementById("waterAdvice").innerHTML=

"Water quality is within acceptable limits. Suitable for daily use.";

}

else{

document.getElementById("waterStatus").innerHTML="🔴 UNSAFE";

document.getElementById("waterStatus").style.color="red";

document.getElementById("waterAdvice").innerHTML=

"Water quality is poor. Treat or filter the water before use.";

}

});