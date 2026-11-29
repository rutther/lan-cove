function showSection(){
  const tabs=[...document.querySelectorAll(".storage-tabs a")];
  if (!tabs.length || document.querySelector(".storage-tabs").hidden) return;
  const selected=tabs.find(link=>link.hash===location.hash)||tabs[0];
  for(const tab of tabs) {
    if(tab===selected)tab.setAttribute("aria-current","page");
    else tab.removeAttribute("aria-current");
  }
  for(const panel of document.querySelectorAll("[data-section]"))
    panel.hidden=panel.dataset.section!==selected.hash.slice(1);
}
addEventListener("hashchange",showSection);
showSection();
