import request from '../utils/request'

/**
 * 🕸️ 知识图谱相关 API 封装
 */
export const graphApi = {
  // 1. 获取图谱可视化数据
  getVisualizeData(keyword) {
    return request.get('/graph/graph/visualize', {
      params: { keyword: keyword }
    })
  }
}