import request from "../utils/request";

export const medicationApi = {
  /** 获取当前用药列表 */
  getMedications() {
    return request.get("/user/medications");
  },
  /** 更新用药列表 */
  updateMedications(medications) {
    return request.put("/user/medications", { medications });
  },
  /** 联合用药安全检测 */
  checkSafety(newDrugs) {
    return request.post("/medication/check", { new_drugs: newDrugs });
  },
};
