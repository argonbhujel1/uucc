import express from "express";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const app = express();
const port = Number(process.env.PORT || 3000);
const dist = path.join(__dirname, "static", "react");

app.disable("x-powered-by");
app.get("/api/health", (_req, res) => res.json({ status: "ok", service: "uucc-node" }));
app.use(express.static(dist, { index: false, maxAge: "1y", immutable: true }));
app.get("*", (_req, res) => res.sendFile(path.join(dist, "index.html")));
app.listen(port, () => console.log(`UUCC public experience listening on :${port}`));
