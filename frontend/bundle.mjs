import { build } from "esbuild";
import { readFile, writeFile, mkdir, copyFile } from "node:fs/promises";
await mkdir("dist", { recursive: true });
for (const x of ["dev", "gate", "chat"])
  await copyFile("src/" + x + ".html", "dist/" + x + ".html");
await build({
  entryPoints: ["src/chat.ts", "src/dev.ts", "src/gate.ts", "src/style.css"],
  bundle: true,
  minify: true,
  format: "esm",
  outdir: "dist",
  target: "es2022",
  loader: { ".woff2": "file" },
  plugins: [
    {
      name: "fonts",
      setup(b) {
        b.onLoad({ filter: /katex\.min\.css$/ }, async (a) => ({
          contents: (await readFile(a.path, "utf8")).replace(
            /(format\(["']?woff2["']?\))[^;]+;/g,
            "$1;",
          ),
          loader: "css",
          resolveDir: a.path.slice(0, a.path.lastIndexOf("/")),
        }));
      },
    },
  ],
});
let licenses = "";
for (let mod of ["katex", "marked", "dompurify", "highlight.js"]) {
  for (let file of ["LICENSE", "LICENSE.md", "LICENSE.txt"]) {
    try {
      licenses +=
        "\n" +
        mod +
        "\n" +
        (await readFile("node_modules/" + mod + "/" + file, "utf8"));
      break;
    } catch {}
  }
}
await writeFile("dist/THIRD_PARTY.txt", licenses);
