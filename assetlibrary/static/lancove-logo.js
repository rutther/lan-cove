// 览库 LAN-COVE. Standalone Web Component; no framework or network requests.
(() => {
  if (customElements.get("lancove-logo")) return;
  const template = document.createElement("template");
  template.innerHTML = `<style>
    :host { display: inline-block; width: 12rem; vertical-align: middle; }
    :host([variant="icon"]) { width: 2rem; }
    :host([hidden]) { display: none; }
    svg { display: block; width: 100%; height: auto; }
    :host([variant="icon"]) [part="letters"] { display: none; }
  </style>
<svg data-lancove-mark="" xmlns="http://www.w3.org/2000/svg" width="2172" height="724" viewBox="0 0 2172 724" aria-hidden="true">
  <title id="title">览库 LAN-COVE</title>
<style>
  @media (prefers-color-scheme: dark) {
    [data-lancove-mark] { --lc-default-ink: #FFF; --lc-default-accent: #4084FF; }
  }
</style>
  <defs>
    <circle id="round-letter" cx="0" cy="0" r="119" fill="none" stroke="currentColor" stroke-width="72"/>
    <clipPath id="c-openings" clipPathUnits="userSpaceOnUse">
      <path d="M-200 -200H268V-191A191 191 0 0 0 89.24413 -67.285503A12 12 0 0 1 85.066818 -61.804661L0 0V-44H-200Z M-200 200H268V191A191 191 0 0 1 89.24413 67.285503A12 12 0 0 0 85.066818 61.804661L0 0V44H-200Z"/>
    </clipPath>
  </defs>
  <g part="letters" fill="var(--lancove-ink, var(--lc-default-ink, #313841))">
    <path id="L" transform="translate(108 212)" d="M 3.997 3.500 C 3.995 3.775, 3.992 70.262, 3.990 151.250 L 3.987 298.500 96.993 298.719 L 190 298.937 190 265.477 L 190 232.017 133.750 231.758 L 77.500 231.500 77.246 117.250 L 76.992 3 40.496 3 C 20.423 3, 3.998 3.225, 3.997 3.500"/>
    <path id="A" fill-rule="evenodd" transform="translate(302 212)" d="M 101.038 46.739 C 91.514 70.807, 79.690 100.625, 74.762 113 C 49.561 176.289, 3 296.685, 3 298.561 C 3 298.815, 20.859 298.905, 42.686 298.761 L 82.373 298.500 92.936 267 L 103.500 235.500 158.620 235.242 L 213.740 234.983 224.620 266.987 L 235.500 298.990 275.317 298.995 L 315.135 299 314.451 296.750 C 313.595 293.935, 298.344 254.292, 289.156 231 C 285.360 221.375, 277.306 200.900, 271.259 185.500 C 262.121 162.229, 223.929 67.030, 203.459 16.500 L 198.193 3.500 158.273 3.239 L 118.354 2.978 101.038 46.739 Z M 158.5 80 L 194.5 177 H 122.5 Z"/>
    <path id="N" transform="translate(624 212)" d="M 3 66.835 C 3 101.944, 3.299 168.544, 3.665 214.835 L 4.329 299 40.762 299 L 77.194 299 76.545 216.250 C 76.188 170.737, 75.685 132.488, 75.429 131.250 C 74.487 126.711, 76.829 129.575, 93 152.738 C 102.075 165.737, 115.384 184.726, 122.575 194.936 C 129.767 205.146, 144.343 225.875, 154.967 241 C 165.592 256.125, 179.195 275.363, 185.197 283.750 L 196.110 299 229.720 299 L 263.330 299 262.665 201.334 C 262.299 147.618, 262 81.018, 262 53.334 L 262 3 225.874 3 L 189.749 3 190.172 88.500 C 190.405 135.525, 190.349 173.977, 190.048 173.948 C 189.746 173.919, 186.800 169.900, 183.500 165.015 C 167.498 141.330, 131.102 88.675, 99.505 43.500 C 89.118 28.650, 78.568 13.479, 76.060 9.787 L 71.500 3.075 37.250 3.037 L 3 3 3 66.835"/>
    <path id="V" transform="translate(1527 212)" d="M 3 3.750 C 3 4.162, 11.131 25.200, 21.069 50.500 C 31.006 75.800, 42.659 105.500, 46.964 116.500 C 51.269 127.500, 57.301 142.875, 60.368 150.667 C 63.436 158.459, 71.767 179.834, 78.882 198.167 C 85.996 216.500, 96.847 244.325, 102.994 260 C 109.141 275.675, 115.067 290.868, 116.162 293.762 L 118.153 299.024 155.768 298.762 L 193.384 298.500 198.331 285.500 C 203.322 272.385, 252.026 146.459, 280.712 72.500 C 296.791 31.046, 307 4.224, 307 3.434 C 307 3.183, 288.888 3.095, 266.750 3.239 L 226.500 3.500 205.155 67 C 172.505 164.127, 156.748 210, 156.035 210 C 155.678 210, 152.189 200.663, 148.280 189.250 C 140.488 166.500, 103.367 59.321, 91.305 24.750 L 83.717 3 43.359 3 C 21.161 3, 3 3.337, 3 3.750"/>
    <path id="E" transform="translate(1847 212)" d="M 3.247 150.750 L 3.500 298.500 108 298.758 C 165.475 298.899, 212.950 298.844, 213.500 298.636 C 214.146 298.390, 214.402 287.051, 214.222 266.628 L 213.945 235 144.972 235 L 76 235 76 206.500 L 76 178 138 178 L 200 178 200 147.500 L 200 117 137.483 117 L 74.967 117 75.233 90.972 L 75.500 64.945 143.570 64.986 C 181.009 65.008, 211.834 64.834, 212.070 64.598 C 212.307 64.362, 212.375 50.406, 212.222 33.584 L 211.943 3 107.468 3 L 2.993 3 3.247 150.750"/>
  </g>
  <g id="hyphen-CO" part="accent" color="var(--lancove-accent, var(--lc-default-accent, #0032FF))" fill="currentColor" transform="translate(1120 362.5)">
    <use id="C" href="#round-letter" clip-path="url(#c-openings)"/>
    <use id="O" href="#round-letter" x="268"/>
    <rect id="hyphen" x="-206" y="-32" width="158" height="64"/>
  </g>
</svg>
`;

  class LanCoveLogo extends HTMLElement {
    static get observedAttributes() { return ["variant"]; }

    constructor() {
      super();
      this.attachShadow({ mode: "open" }).append(template.content.cloneNode(true));
    }

    connectedCallback() {
      if (!this.hasAttribute("role")) this.setAttribute("role", "img");
      if (!this.hasAttribute("aria-label") && !this.hasAttribute("aria-labelledby")) {
        this.setAttribute("aria-label", "览库 LAN-COVE");
      }
    }

    attributeChangedCallback() {
      const icon = this.getAttribute("variant") === "icon";
      const svg = this.shadowRoot.querySelector("svg");
      svg.setAttribute("viewBox", icon ? "892.5 26.5 672 672" : "0 0 2172 724");
      svg.setAttribute("width", icon ? "512" : "2172");
      svg.setAttribute("height", icon ? "512" : "724");
    }
  }

  customElements.define("lancove-logo", LanCoveLogo);
})();
