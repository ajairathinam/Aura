// timerWorker.js

// Worker runs in background even if tab inactive

let timer = 60000; // 60 seconds

function startTimer(){

    setInterval(function(){

        // send message to main page every 60 seconds
        postMessage("check");

    }, timer);

}

// start worker timer
startTimer();


// optional: listen for messages from main thread
self.onmessage = function(e){

    if(e.data === "reset"){
        // restart timer if needed
        startTimer();
    }

};