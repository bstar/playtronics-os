import worker from '../infra/updates.mjs'
import assert from 'node:assert/strict'
import {timingSafeEqual} from 'node:crypto'
crypto.subtle.timingSafeEqual ??= timingSafeEqual
const env = {READ:'a', WRITE:'b',FEED:{head:async () => ({size:1,httpEtag:'"test"'})}}
const auth = 'Basic '+btoa('playtronics:a')
for (const [key,status,token,method] of [
  ['development/ext4-desktop',200,auth],['development/btrfs-developer-zen',200,auth],
  ['development/ext4-desktop-foo',404,auth],['development/ext4-desktop-lts',401,''],
  ['development/ext4-desktop-latest',403,auth,'PUT']]) {
  const r = await worker.fetch(new Request('https://updates.playtronics.industries/'+key,
      {method:method||'HEAD',headers:{Authorization:token}}),env)
  assert.equal(r.status,status)
}
