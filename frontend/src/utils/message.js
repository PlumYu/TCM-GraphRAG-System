// src/utils/message.js

export const Message = {
  // 默认 type 为 'error'
  show(text, type = "error") {
    // 1. 动态创建一个 div
    const el = document.createElement("div");
    el.innerText = text;

    // 2. 根据类型定义颜色
    const bgColor =
      type === "success"
        ? "#f0fdf4"
        : type === "warning"
          ? "#fffbeb"
          : "#fef2f2";
    const textColor =
      type === "success"
        ? "#166534"
        : type === "warning"
          ? "#b45309"
          : "#991b1b";
    const borderColor =
      type === "success"
        ? "#bbf7d0"
        : type === "warning"
          ? "#fde68a"
          : "#fecaca";

    // 3. 纯代码注入极简高级样式
    el.style.cssText = `
      position: fixed;
      top: 20px;
      left: 50%;
      transform: translate(-50%, -20px);
      background-color: ${bgColor};
      color: ${textColor};
      border: 1px solid ${borderColor};
      padding: 10px 20px;
      border-radius: 8px;
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
      font-size: 14px;
      font-weight: 500;
      z-index: 9999;
      opacity: 0;
      transition: all 0.3s cubic-bezier(0.23, 1, 0.32, 1);
      pointer-events: none;
    `;

    // 4. 挂载到 body 上
    document.body.appendChild(el);

    // 5. 触发浏览器重排，实现平滑下滑出现的动画
    void el.offsetWidth;
    el.style.opacity = "1";
    el.style.transform = "translate(-50%, 0)";

    // 6. 3秒后自动淡出并销毁
    setTimeout(() => {
      el.style.opacity = "0";
      el.style.transform = "translate(-50%, -20px)";
      setTimeout(() => {
        if (document.body.contains(el)) {
          document.body.removeChild(el);
        }
      }, 300); // 等待动画执行完毕再移除 DOM
    }, 3000);
  },

  // 提供便捷调用方法
  success(text) {
    this.show(text, "success");
  },
  error(text) {
    this.show(text, "error");
  },
  warning(text) {
    this.show(text, "warning");
  },
};
