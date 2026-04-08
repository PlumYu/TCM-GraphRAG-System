import request from "../utils/request";

export const comparisonApi = {
  /** 对比 2-3 种药品 */
  compare(drugIds) {
    return request.post("/drugs/compare", { drug_ids: drugIds });
  },
};
