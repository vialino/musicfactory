class Take extends AudioWorkletProcessor{
  process(inputs){
    const data=inputs[0]?.[0]
    if(data)this.port.postMessage({frame:currentFrame,data})
    return true
  }
}
registerProcessor('take',Take)
