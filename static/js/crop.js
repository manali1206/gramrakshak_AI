const image=document.getElementById("image");

const preview=document.getElementById("preview");

image.addEventListener("change",()=>{

const file=image.files[0];

if(file){

preview.src=URL.createObjectURL(file);

preview.style.display="block";

}

});

document.getElementById("cropForm").addEventListener("submit",async(e)=>{

e.preventDefault();

const file=image.files[0];

if(!file){

alert("Select an image.");

return;

}

const formData=new FormData();

formData.append("image",file);

document.getElementById("result").innerHTML=

"<h2>🤖 AI is analyzing...</h2>";

try{

const response=await fetch("/api/crop-detect",{

method:"POST",

body:formData

});

const data=await response.json();

document.getElementById("result").innerHTML=`

<h2>${data.label}</h2>

<hr>

<p><strong>Confidence :</strong> ${data.confidence}%</p>

<p><strong>Severity :</strong> ${data.severity}</p>

<p><strong>Recommendation :</strong></p>

<p>${data.advice}</p>

`;

}

catch{

document.getElementById("result").innerHTML=

"<h2>Prediction Failed.</h2>";

}

});