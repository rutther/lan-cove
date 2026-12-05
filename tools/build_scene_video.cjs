/* From the project root:
   npm install --prefix build/scene-video-toolchain --ignore-scripts mediabunny@1.66.5
   Uses esbuild from the scene renderer build. */
const fs = require("node:fs");
const path = require("node:path");
const esbuild = require(path.resolve("build/scene-toolchain/node_modules/esbuild"));
const base = path.resolve("build/scene-video-toolchain");
const out = path.resolve("assetlibrary/catalogui/vendor");
esbuild.buildSync({
  stdin: {resolveDir: base, contents: 'export {Output,BufferTarget,Mp4OutputFormat,WebMOutputFormat,CanvasSource,canEncodeVideo,EncodedPacket,EncodedVideoPacketSource} from "mediabunny";'},
  format: "esm", platform: "browser", target: "es2022", bundle: true, minify: true, legalComments: "inline",
  outfile: path.join(out,"scene-video-codecs.js")
});
const pkg = path.join(base,"node_modules/mediabunny");
const version = JSON.parse(fs.readFileSync(path.join(pkg,"package.json"),"utf8")).version;
fs.writeFileSync(path.join(out,"mediabunny.LICENSE"),"Mediabunny "+version+" · original source: https://registry.npmjs.org/mediabunny/-/mediabunny-"+version+".tgz\n\n"+fs.readFileSync(path.join(pkg,"LICENSE"),"utf8"));
