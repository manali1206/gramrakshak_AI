document.getElementById("healthForm").addEventListener("submit",function(e){

e.preventDefault();

const fever=document.getElementById("fever").value;

const cough=document.getElementById("cough").value;

const fatigue=document.getElementById("fatigue").value;

if(fever==="Yes" && cough==="Yes" && fatigue==="Yes"){

document.getElementById("disease").innerHTML="⚠ High Infection Risk";

document.getElementById("disease").style.color="red";

document.getElementById("healthAdvice").innerHTML=

"Please consult a healthcare professional as soon as possible and stay hydrated.";

}

else if(fever==="Yes" || cough==="Yes"){

document.getElementById("disease").innerHTML="🟠 Mild Symptoms";

document.getElementById("disease").style.color="orange";

document.getElementById("healthAdvice").innerHTML=

"Monitor your symptoms, take adequate rest, and seek medical advice if they worsen.";

}

else{

document.getElementById("disease").innerHTML="🟢 Healthy";

document.getElementById("disease").style.color="green";

document.getElementById("healthAdvice").innerHTML=

"No major symptoms detected. Continue maintaining a healthy lifestyle.";

}

});