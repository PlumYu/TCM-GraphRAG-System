import request from "../utils/request";

export const tipsApi = {
  /** 获取个性化科普内容 */
  getPersonalized() {
    return request.get("/tips/personalized");
  },
};
