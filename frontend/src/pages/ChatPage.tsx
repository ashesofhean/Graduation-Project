import React, { useEffect, useState, useRef, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import {
  Layout, Input, Button, Card, Space, Typography, Tag, Spin,
  List, Popconfirm, message, Empty, Avatar,
} from "antd";
import {
  SendOutlined, DeleteOutlined, ArrowLeftOutlined,
  UserOutlined, RobotOutlined, FileTextOutlined,
  StopOutlined,
} from "@ant-design/icons";
import ReactMarkdown from "react-markdown";
import {
  getMessages, listConversations, deleteConversation,
  chatSSE,
} from "../services/api";

const { Header, Sider, Content } = Layout;
const { Title, Text } = Typography;
const { TextArea } = Input;

interface MessageItem {
  id: string; role: string; content: string;
  sources: any[]; created_at: string;
}

interface ConvItem {
  id: string; kb_id: string; title: string;
  updated_at: string;
}

export default function ChatPage() {
  const { convId } = useParams<{ convId: string }>();
  const navigate = useNavigate();
  const [convs, setConvs] = useState<ConvItem[]>([]);
  const [messages, setMessages] = useState<MessageItem[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [loading, setLoading] = useState(true);
  const [abortCtrl, setAbortCtrl] = useState<AbortController | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [currentKBId, setCurrentKBId] = useState<string>("");

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => { scrollToBottom(); }, [messages]);

  // 加载对话列表
  const fetchConvs = useCallback(async () => {
    try {
      const data = await listConversations();
      setConvs(data.items || []);
    } catch { /* ignore */ }
  }, []);

  // 加载历史消息
  const fetchMessages = useCallback(async () => {
    if (!convId) return;
    setLoading(true);
    try {
      const data = await getMessages(convId);
      setMessages(data || []);
    } catch (err: any) {
      message.error("加载对话失败");
    } finally {
      setLoading(false);
    }
  }, [convId]);

  useEffect(() => { fetchConvs(); fetchMessages(); }, [fetchConvs, fetchMessages]);

  // 从对话列表中获取当前对话的 kb_id
  useEffect(() => {
    const conv = convs.find((c) => c.id === convId);
    if (conv) setCurrentKBId(conv.kb_id);
  }, [convs, convId]);

  // 发送消息
  const handleSend = async () => {
    if (!input.trim() || sending || !convId) return;
    if (!currentKBId) {
      message.error("无法确定知识库ID，请返回重新开始对话");
      return;
    }

    const question = input.trim();
    setInput("");
    setSending(true);

    // 添加临时用户消息
    const tempUserMsg: MessageItem = {
      id: `temp_${Date.now()}`,
      role: "user",
      content: question,
      sources: [],
      created_at: new Date().toISOString(),
    };
    // 添加空的 AI 占位消息
    const tempAIMsg: MessageItem = {
      id: `temp_ai_${Date.now()}`,
      role: "assistant",
      content: "",
      sources: [],
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, tempUserMsg, tempAIMsg]);

    const ctrl = chatSSE(
      convId,
      currentKBId,
      question,
      // onToken
      (token) => {
        setMessages((prev) => {
          const updated = [...prev];
          const last = updated[updated.length - 1];
          if (last && last.role === "assistant" && last.id.startsWith("temp_ai_")) {
            updated[updated.length - 1] = { ...last, content: last.content + token };
          }
          return updated;
        });
      },
      // onDone
      (sources) => {
        setMessages((prev) => {
          const updated = [...prev];
          const last = updated[updated.length - 1];
          if (last && last.role === "assistant") {
            updated[updated.length - 1] = { ...last, sources };
          }
          return updated;
        });
        setSending(false);
        setAbortCtrl(null);
        // 刷新对话列表（更新标题）
        fetchConvs();
      },
      // onError
      (errMsg) => {
        message.error(errMsg);
        setMessages((prev) => {
          const updated = [...prev];
          const last = updated[updated.length - 1];
          if (last && last.role === "assistant" && last.content === "") {
            updated[updated.length - 1] = {
              ...last,
              content: `❌ 出错了：${errMsg}`,
            };
          }
          return updated;
        });
        setSending(false);
        setAbortCtrl(null);
      }
    );
    setAbortCtrl(ctrl);
  };

  const handleStop = () => {
    abortCtrl?.abort();
    setSending(false);
    setAbortCtrl(null);
  };

  const handleDeleteConv = async (id: string) => {
    await deleteConversation(id);
    message.success("已删除");
    if (id === convId) {
      navigate("/kbs");
    } else {
      fetchConvs();
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <Layout style={{ minHeight: "100vh" }}>
      {/* 侧边栏：对话列表 */}
      <Sider width={280} style={{ background: "#fff", borderRight: "1px solid #f0f0f0" }}>
        <div style={{ padding: "16px", borderBottom: "1px solid #f0f0f0" }}>
          <Button
            type="primary" block icon={<ArrowLeftOutlined />}
            onClick={() => navigate("/kbs")}
          >
            返回知识库
          </Button>
        </div>
        <List
          dataSource={convs}
          style={{ overflow: "auto", flex: 1 }}
          renderItem={(item) => (
            <List.Item
              style={{
                padding: "8px 16px",
                cursor: "pointer",
                background: item.id === convId ? "#e6f4ff" : "transparent",
              }}
              onClick={() => navigate(`/chat/${item.id}`)}
            >
              <div style={{ flex: 1, overflow: "hidden" }}>
                <Text ellipsis style={{ width: 200 }}>{item.title}</Text>
                <br />
                <Text type="secondary" style={{ fontSize: 11 }}>
                  {item.updated_at ? new Date(item.updated_at).toLocaleString("zh-CN") : ""}
                </Text>
              </div>
              <Popconfirm title="删除？" onConfirm={(e) => { e?.stopPropagation(); handleDeleteConv(item.id); }}>
                <Button
                  type="text" size="small" danger icon={<DeleteOutlined />}
                  onClick={(e) => e.stopPropagation()}
                />
              </Popconfirm>
            </List.Item>
          )}
          locale={{ emptyText: "暂无对话" }}
        />
      </Sider>

      {/* 主聊天区域 */}
      <Content style={{ display: "flex", flexDirection: "column", height: "100vh" }}>
        {/* 消息列表 */}
        <div style={{ flex: 1, overflow: "auto", padding: "16px 24px" }}>
          {loading ? (
            <div style={{ textAlign: "center", marginTop: 100 }}>
              <Spin size="large" />
            </div>
          ) : messages.length === 0 ? (
            <Empty description="开始提问吧" style={{ marginTop: 100 }} />
          ) : (
            messages.map((msg) => (
              <div key={msg.id} style={{ marginBottom: 24 }}>
                {/* 用户消息 */}
                {msg.role === "user" && (
                  <div style={{ display: "flex", justifyContent: "flex-end" }}>
                    <div style={{ maxWidth: "75%", display: "flex", gap: 8 }}>
                      <div
                        style={{
                          background: "#1677ff", color: "#fff",
                          borderRadius: "12px 12px 4px 12px",
                          padding: "10px 16px",
                          whiteSpace: "pre-wrap",
                        }}
                      >
                        {msg.content}
                      </div>
                      <Avatar icon={<UserOutlined />} style={{ background: "#1677ff", flexShrink: 0 }} />
                    </div>
                  </div>
                )}

                {/* AI 消息 */}
                {msg.role === "assistant" && (
                  <div style={{ display: "flex", gap: 8 }}>
                    <Avatar icon={<RobotOutlined />} style={{ background: "#52c41a", flexShrink: 0 }} />
                    <div style={{ maxWidth: "75%" }}>
                      <div
                        style={{
                          background: "#f5f5f5",
                          borderRadius: "12px 12px 12px 4px",
                          padding: "10px 16px",
                        }}
                      >
                        {msg.content ? (
                          <ReactMarkdown>{msg.content}</ReactMarkdown>
                        ) : (
                          <Text type="secondary">思考中...</Text>
                        )}
                      </div>

                      {/* 引用来源 */}
                      {msg.sources && msg.sources.length > 0 && (
                        <div style={{ marginTop: 8 }}>
                          <Text type="secondary" style={{ fontSize: 12 }}>
                            <FileTextOutlined /> 参考来源：
                          </Text>
                          {msg.sources.map((s: any, i: number) => (
                            <Tag key={i} style={{ marginTop: 4, fontSize: 11 }} color="blue">
                              {s.doc_name} {s.page_number ? `P.${s.page_number}` : ""}
                            </Tag>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            ))
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* 输入区域 */}
        <div style={{ padding: "12px 24px", borderTop: "1px solid #f0f0f0", background: "#fff" }}>
          <div style={{ display: "flex", gap: 12 }}>
            <TextArea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="输入问题，基于知识库内容提问..."
              autoSize={{ minRows: 1, maxRows: 4 }}
              disabled={sending}
              style={{ flex: 1 }}
            />
            {sending ? (
              <Button
                type="primary" danger icon={<StopOutlined />}
                onClick={handleStop} style={{ height: "auto" }}
              >
                停止
              </Button>
            ) : (
              <Button
                type="primary" icon={<SendOutlined />}
                onClick={handleSend} disabled={!input.trim()}
                style={{ height: "auto" }}
              >
                发送
              </Button>
            )}
          </div>
          <Text type="secondary" style={{ fontSize: 11, marginTop: 4, display: "block" }}>
            Enter 发送 · Shift+Enter 换行
          </Text>
        </div>
      </Content>
    </Layout>
  );
}
