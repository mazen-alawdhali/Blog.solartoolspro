export default async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  if (req.method === 'OPTIONS') return res.status(200).end();

  const url = process.env.KV_REST_API_URL || process.env.UPSTASH_REDIS_REST_URL;
  const token = process.env.KV_REST_API_TOKEN || process.env.UPSTASH_REDIS_REST_TOKEN;
  if (!url || !token) return res.status(500).json({ error: 'Missing Redis config' });

  const rawKey = String(req.query.key || 'blog_total').replace(/[^a-zA-Z0-9_-]/g, '');
  const mode = req.query.mode === 'hit' ? 'incr' : 'get';

  try {
    const r = await fetch(`${url}/${mode}/${rawKey}`, {
      headers: { Authorization: `Bearer ${token}` }
    });
    const data = await r.json();
    const count = Number(data.result || 0);
    return res.status(200).json({ key: rawKey, count });
  } catch (e) {
    return res.status(500).json({ count: 0 });
  }
}

