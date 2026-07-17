document.getElementById("weatherForm").addEventListener("submit",function(e){

e.preventDefault();

const city=document.getElementById("city").value;

document.getElementById("temp").innerHTML="29 °C";

document.getElementById("humidity").innerHTML="74 %";

document.getElementById("wind").innerHTML="18 km/h";

document.getElementById("risk").innerHTML="LOW";

document.getElementById("risk").style.color="green";

document.getElementById("recommendation").innerHTML=

"Weather conditions are normal. Continue agricultural activities while monitoring daily forecasts.";

});