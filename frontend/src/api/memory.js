import request from "../utils/request";

/**
 * Memory API module for user memory management (MEMO-05)
 */
export const memoryApi = {
  /**
   * Get all memories for current user
   * @returns {Promise<{constitution: string|null, allergies: string[], preferences: string[], history: Array<{id: string, content: string, category: string}>}>}
   */
  getMemories() {
    return request.get("/memories");
  },

  /**
   * Delete a specific memory
   * @param {string} memoryId - The memory ID to delete
   * @returns {Promise<{status: string, id: string}>}
   */
  deleteMemory(memoryId) {
    return request.delete(`/memories/${memoryId}`);
  },

  /**
   * Add a new memory manually
   * @param {string} content - Memory content
   * @param {string} category - Memory category (constitution, allergies, preferences, history)
   * @returns {Promise<{id: string, content: string, category: string}>}
   */
  addMemory(content, category = "history") {
    return request.post("/memories", { content, category });
  },
};