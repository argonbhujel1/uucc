import express from "express";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const app = express();
const publicDir = path.join(__dirname, "public");

app.disable("x-powered-by");
app.disable("etag");
app.use(express.json({ limit: "32kb" }));
app.use(express.static(publicDir, { index: false, maxAge: "1y", immutable: true }));

app.get("/api/health", (_req, res) => {
  res.set("Cache-Control", "no-store");
  res.status(200).json({ status: "ok", service: "uucc-public-api" });
});

app.get("/api/status", (_req, res) => {
  res.set("Cache-Control", "no-store");
  res.status(200).json({
    name: "Universal Utility & Computing Company",
    status: "operational",
  });
});

app.use("/api", (_req, res) => res.status(404).json({ error: "API route not found" }));

app.get("/{*splat}", (_req, res) => {
  res.set("Cache-Control", "no-cache");
  res.sendFile(path.join(publicDir, "index.html"));
});

export default app;
