import request from "../utils/request";

export const tongueApi = {
  analyze(file) {
    const formData = new FormData();
    formData.append("file", file);
    return request.post("/tongue/analyze", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 60000,
    });
  },

  /** 通用图片描述（非舌诊），用于聊天场景 */
  describe(file, prompt = "") {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("prompt", prompt);
    return request.post("/tongue/describe", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 60000,
    });
  },

  /** 舌诊测体质：上传舌象 → 分析 + 提取体质（不写库） */
  constitutionTest(file) {
    const formData = new FormData();
    formData.append("file", file);
    return request.post("/tongue/constitution-test", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 60000,
    });
  },

  /** 用户确认后，将舌诊体质写入档案 */
  constitutionSave(constitutions) {
    return request.post("/tongue/constitution-save", { constitutions });
  },
};
