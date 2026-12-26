const allowed = /^(?:trust|bootstrap|development\/(?:ext4|btrfs)-(?:desktop|developer)(?:-(?:zen|lts|latest))?|cache\/(?:nix-cache-info|[a-z0-9]{32}\.narinfo|nar\/[a-z0-9]{52}\.nar\.zst))$/;
function matches(actual, expected) {
  const enc = new TextEncoder();
  const a = enc.encode(actual), b = enc.encode(expected);
  return a.length === b.length && crypto.subtle.timingSafeEqual(a, b);
}
export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    const key = url.pathname.slice(1);
    const auth = req.headers.get("Authorization") || "";
    const writer = env.WRITE && matches(auth, "Bearer " + env.WRITE);
    if (url.protocol !== "https:" || !(writer || (env.READ &&
        matches(auth, "Basic " + btoa("playtronics:" + env.READ))))) {
      return new Response(null, {status:401, headers:{"WWW-Authenticate":'Basic realm="Playtronics"'}});
    }
    const bucket = env.FEED;
    const q = url.searchParams;
    if (writer && key === "_inventory" && req.method === "GET") {
      const page = await bucket.list({cursor:q.get("cursor") || undefined, include:["customMetadata"]});
      return Response.json({cursor:page.cursor, objects:page.objects.map(o => [o.key,o.customMetadata?.sha256])});
    }
    if (!allowed.test(key)) return new Response(null,{status:404});
    if (["GET","HEAD"].includes(req.method)) {
      const obj = await (req.method === "GET" ? bucket.get(key) : bucket.head(key));
      if (!obj) return new Response(null,{status:404});
      return new Response(obj.body ?? null,{headers:{
        "Content-Type":"application/octet-stream","Content-Length":String(obj.size),
        "Cache-Control":"private, no-store, no-transform","ETag":obj.httpEtag
      }});
    }
    if (!writer) return new Response(null,{status:403});
    const sha256 = req.headers.get("X-SHA256");
    if (!/^[0-9a-f]{64}$/.test(sha256)) return new Response(null,{status:400});
    const customMetadata = {sha256};
    if (q.has("id")) {
      const upload = bucket.resumeMultipartUpload(key,q.get("id"));
      if (req.method === "PUT") return Response.json(await upload.uploadPart(Number(q.get("part")),req.body));
      if (req.method === "POST") await upload.complete(await req.json());
      else if (req.method === "DELETE") await upload.abort();
      else return new Response(null,{status:405});
    } else if (req.method === "POST") {
      const upload = await bucket.createMultipartUpload(key,{customMetadata});
      return Response.json(upload.uploadId);
    } else if (req.method === "PUT") {
      await bucket.put(key,req.body,{sha256,customMetadata});
    } else return new Response(null,{status:405});
    return new Response(null,{status:204});
  }
};
