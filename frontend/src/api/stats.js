import request from "../utils/request";

export const statsApi = {
  getDashboard() {
    return request.get("/stats/dashboard");
  },
};
