/** API 请求封装 */

import axios, { AxiosError } from "axios";

const api = axios.create({
  baseURL: "/api/v1",
  timeout: 30000,
});

// 请求拦截器：自动带 token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// 响应拦截器：401 跳登录
api.interceptors.response.use(
  (res) => res,
  (err: AxiosError) => {
    if (err.response?.status === 401) {
      localStorage.removeItem("access_token");
      window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

// ====== 认证 ======
export async function register(username: string, email: string, password: string) {
  const res = await api.post("/auth/register", { username, email, password });
  return res.data;
}

export async function login(username: string, password: string) {
  const res = await api.post("/auth/login", { username, password });
  return res.data;
}

// ====== 知识库 ======
export async function listKBs(page = 1, pageSize = 20) {
  const res = await api.get("/knowledge-bases", { params: { page, page_size: pageSize } });
  return res.data;
}

export async function createKB(data: { name: string; description?: string; chunk_size?: number }) {
  const res = await api.post("/knowledge-bases", data);
  return res.data;
}

export async function deleteKB(kbId: string) {
  return api.delete(`/knowledge-bases/${kbId}`);
}

// ====== 文档 ======
export async function listDocuments(kbId: string, page = 1, pageSize = 20) {
  const res = await api.get(`/knowledge-bases/${kbId}/documents`, {
    params: { page, page_size: pageSize },
  });
  return res.data;
}

export async function uploadDocument(kbId: string, file: File) {
  const formData = new FormData();
  formData.append("file", file);
  const res = await api.post(`/knowledge-bases/${kbId}/documents`, formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}

export async function deleteDocument(kbId: string, docId: string) {
  return api.delete(`/knowledge-bases/${kbId}/documents/${docId}`);
}

// ====== 对话 ======
export async function createConversation(kbId: string, title = "新对话") {
  const res = await api.post("/conversations", { kb_id: kbId, title });
  return res.data;
}

export async function listConversations(page = 1, pageSize = 20) {
  const res = await api.get("/conversations", { params: { page, page_size: pageSize } });
  return res.data;
}

export async function deleteConversation(convId: string) {
  return api.delete(`/conversations/${convId}`);
}

export async function getMessages(convId: string) {
  const res = await api.get(`/conversations/${convId}/messages`);
  return res.data;
}

// ====== 问答 (SSE) ======
export function chatSSE(
  convId: string,
  kbId: string,
  question: string,
  onToken: (token: string) => void,
  onDone: (sources: any[]) => void,
  onError: (msg: string) => void
): AbortController {
  const controller = new AbortController();
  const token = localStorage.getItem("access_token");

  fetch(`/api/v1/conversations/${convId}/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ question, kb_id: kbId }),
    signal: controller.signal,
  }).then(async (response) => {
    if (!response.ok) {
      const errData = await response.json().catch(() => ({}));
      onError((errData as any).detail || "请求失败");
      return;
    }
    const reader = response.body?.getReader();
    if (!reader) { onError("无法读取流式响应"); return; }

    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      const lines = buffer.split("\n");
      buffer = lines.pop() || "";

      for (const line of lines) {
        if (line.startsWith("data:")) {
          try {
            const data = JSON.parse(line.slice(5).trim());
            if (line.includes("event: token") || data.content) {
              onToken(data.content || "");
            } else if (line.includes("event: done") || data.sources) {
              onDone(data.sources || []);
            } else if (line.includes("event: error") || data.message) {
              onError(data.message || "未知错误");
            }
          } catch {
            // 非 JSON 行跳过
          }
        }
      }
    }
  }).catch((err) => {
    if (err.name !== "AbortError") {
      onError(err.message);
    }
  });

  return controller;
}
