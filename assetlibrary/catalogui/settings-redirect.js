const storage=location.pathname.endsWith("/storage.html");
const section=storage ? "storage"+(location.hash.length>1?"/"+location.hash.slice(1):"") : "display";
location.replace("access.html"+location.search+"#"+section);
