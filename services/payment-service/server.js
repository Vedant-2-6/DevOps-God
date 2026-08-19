const http = require('http');

const PORT = process.env.PORT || 3000;

const server = http.createServer((req, res) => {
    if (req.url === '/healthz') {
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ status: 'UP', service: 'payment-service', version: 'v1.9.4' }));
    } else if (req.url === '/api/v1/charge' && req.method === 'POST') {
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ status: 'SUCCESS', transaction_id: 'txn_' + Math.random().toString(36).substring(7) }));
    } else {
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ message: 'Payment Service Running' }));
    }
});

server.listen(PORT, () => {
    console.log(`Payment service listening on port ${PORT}`);
});
