// Optional independent baseline. Install @desert-ant-labs/uhm separately.
import { Uhm } from '@desert-ant-labs/uhm/native'
import { execFileSync } from 'node:child_process'
const model = await Uhm.load()
for (const name of ['filler','stretch']) {
  const bytes = execFileSync('ffmpeg',['-v','error','-i', 'examples/'+name+'-before.wav','-f','f32le','pipe:1'])
  const samples = new Float32Array(bytes.buffer, bytes.byteOffset, bytes.length/4)
  console.log(name,(await model.detect(samples,16000,{minConfidence:.35,minDurationSec:.10})).fillers)
}
model.dispose()
