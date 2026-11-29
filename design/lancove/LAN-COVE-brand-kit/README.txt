览库 LAN-COVE · 石墨 × 亮蓝
白底完整字标使用石墨色 #313841 和亮蓝色 #0032FF。
网站图标取自字标中的 -CO，使用亮蓝色 #0032FF。

将 web 文件夹里的图标复制到网站根目录，在网页 <head> 中加入以下三行。
<link rel="icon" href="/favicon.ico" sizes="16x16 32x32 48x48">
<link rel="icon" href="/favicon-adaptive.svg" type="image/svg+xml" sizes="any">
<link rel="apple-touch-icon" href="/apple-touch-icon.png" sizes="180x180">

部署在子目录时，把以上路径改为对应的子目录路径。

可变色的网页组件

打开 preview.html 可切换背景，也可分别调节外侧字母和 -CO 的颜色。
把 web/lancove-logo.js 放到网站，在页面中加载一次，即可多次使用以下标签。

<script defer src="/web/lancove-logo.js"></script>
<lancove-logo></lancove-logo>
<lancove-logo variant="icon"></lancove-logo>

组件默认跟随系统的浅色或深色偏好。网站有自己的主题设置时，在页面或局部容器上设置两个 CSS 变量。下面的例子假定网站把当前主题写在 data-theme 属性里。

[data-theme="light"] {
  --lancove-ink: #313841;
  --lancove-accent: #0032FF;
}
[data-theme="dark"] {
  --lancove-ink: #B8BFC8;
  --lancove-accent: #6684FF;
}

--lancove-ink 控制 LAN 和 VE，--lancove-accent 控制短横、C 和 O。可在单个组件上覆盖这两个变量。用 CSS width 设置组件大小。
网页背景色由页面管理。组件响应同一个主题设置，直接改变 background-color 本身不会触发颜色切换。

纯 HTML 模板可以内联 web/lancove-logo.svg，也支持上述两个变量。通过 img 引用这个 SVG 时，外层页面的品牌颜色变量不会进入图片。
LAN-COVE-on-black.svg 是适用于深色页面的透明底固定配色字标。LAN-COVE-on-black.png 是纯黑底成品。
web/favicon-adaptive.svg 使用浏览器传入的明暗偏好。原有 web/favicon.svg 提供固定亮蓝图标。
