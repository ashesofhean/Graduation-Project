import React, { useEffect, useState, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import {
  Layout, Card, Button, Table, Space, Modal, Form, Input,
  InputNumber, Upload, message, Popconfirm, Typography, Tag,
} from "antd";
import {
  PlusOutlined, DeleteOutlined, LogoutOutlined, MessageOutlined,
  UploadOutlined, InboxOutlined,
} from "@ant-design/icons";
import type { ColumnsType } from "antd/es/table";
import {
  listKBs, createKB, deleteKB,
  listDocuments, uploadDocument, deleteDocument,
  createConversation,
} from "../services/api";

const { Header, Content } = Layout;
const { Title } = Typography;
const { Dragger } = Upload;

interface KBItem {
  id: string; name: string; description: string;
  document_count: number; created_at: string;
}

interface DocItem {
  id: string; filename: string; file_type: string;
  status: string; chunk_count: number; created_at: string;
}

export default function KBListPage() {
  const navigate = useNavigate();
  const [kbs, setKBs] = useState<KBItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [uploadModalOpen, setUploadModalOpen] = useState(false);
  const [currentKB, setCurrentKB] = useState<KBItem | null>(null);
  const [docs, setDocs] = useState<DocItem[]>([]);
  const [docsLoading, setDocsLoading] = useState(false);
  const [form] = Form.useForm();

  const fetchKBs = useCallback(async () => {
    setLoading(true);
    try {
      const data = await listKBs();
      setKBs(data.items || []);
    } catch (err: any) {
      message.error(err.response?.data?.detail || "获取知识库列表失败");
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchDocs = useCallback(async (kbId: string) => {
    setDocsLoading(true);
    try {
      const data = await listDocuments(kbId);
      setDocs(data.items || []);
    } catch (err: any) {
      message.error("获取文档列表失败");
    } finally {
      setDocsLoading(false);
    }
  }, []);

  useEffect(() => { fetchKBs(); }, [fetchKBs]);

  const handleCreate = async (values: any) => {
    try {
      await createKB(values);
      message.success("知识库创建成功");
      setCreateModalOpen(false);
      form.resetFields();
      fetchKBs();
    } catch (err: any) {
      message.error(err.response?.data?.detail || "创建失败");
    }
  };

  const handleDeleteKB = async (kbId: string) => {
    try {
      await deleteKB(kbId);
      message.success("知识库已删除");
      fetchKBs();
    } catch (err: any) {
      message.error("删除失败");
    }
  };

  const handleUpload = async (file: File) => {
    if (!currentKB) return;
    try {
      const data = await uploadDocument(currentKB.id, file);
      message.success(`文档 "${data.filename}" 已上传，正在后台处理...`);
      // 定时刷新文档列表
      setTimeout(() => fetchDocs(currentKB.id), 2000);
      setTimeout(() => fetchDocs(currentKB.id), 5000);
    } catch (err: any) {
      message.error(err.response?.data?.detail || "上传失败");
    }
    return false; // 阻止默认上传行为
  };

  const handleStartChat = async (kb: KBItem) => {
    try {
      const conv = await createConversation(kb.id, `与 ${kb.name} 的对话`);
      navigate(`/chat/${conv.id}`);
    } catch (err: any) {
      message.error("创建对话失败");
    }
  };

  const statusTag = (status: string) => {
    const map: Record<string, { color: string; text: string }> = {
      pending: { color: "default", text: "等待处理" },
      parsing: { color: "processing", text: "处理中" },
      done: { color: "success", text: "已完成" },
      failed: { color: "error", text: "失败" },
    };
    const info = map[status] || map.pending;
    return <Tag color={info.color}>{info.text}</Tag>;
  };

  const kbColumns: ColumnsType<KBItem> = [
    { title: "名称", dataIndex: "name", key: "name" },
    { title: "描述", dataIndex: "description", key: "description", ellipsis: true },
    { title: "文档数", dataIndex: "document_count", key: "document_count", width: 100 },
    { title: "创建时间", dataIndex: "created_at", key: "created_at", width: 180,
      render: (v: string) => v ? new Date(v).toLocaleString("zh-CN") : "-" },
    {
      title: "操作", key: "actions", width: 280,
      render: (_, record) => (
        <Space>
          <Button
            size="small"
            icon={<UploadOutlined />}
            onClick={() => {
              setCurrentKB(record);
              setUploadModalOpen(true);
              fetchDocs(record.id);
            }}
          >
            管理文档
          </Button>
          <Button
            type="primary" size="small"
            icon={<MessageOutlined />}
            onClick={() => handleStartChat(record)}
          >
            开始问答
          </Button>
          <Popconfirm title="确定删除？" onConfirm={() => handleDeleteKB(record.id)}>
            <Button size="small" danger icon={<DeleteOutlined />} />
          </Popconfirm>
        </Space>
      ),
    },
  ];

  const docColumns: ColumnsType<DocItem> = [
    { title: "文件名", dataIndex: "filename", key: "filename" },
    { title: "类型", dataIndex: "file_type", key: "file_type", width: 80 },
    { title: "状态", dataIndex: "status", key: "status", width: 100, render: statusTag },
    { title: "分块数", dataIndex: "chunk_count", key: "chunk_count", width: 80 },
    { title: "上传时间", dataIndex: "created_at", key: "created_at", width: 160,
      render: (v: string) => v ? new Date(v).toLocaleString("zh-CN") : "-" },
    {
      title: "操作", key: "actions", width: 80,
      render: (_, record) => (
        <Popconfirm title="确定删除？" onConfirm={async () => {
          if (!currentKB) return;
          await deleteDocument(currentKB.id, record.id);
          message.success("已删除");
          fetchDocs(currentKB.id);
          fetchKBs();
        }}>
          <Button size="small" danger icon={<DeleteOutlined />} />
        </Popconfirm>
      ),
    },
  ];

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Header style={{ display: "flex", justifyContent: "space-between", alignItems: "center",
                       background: "#001529", padding: "0 24px" }}>
        <Title level={3} style={{ color: "#fff", margin: 0 }}>📚 智能知识问答系统</Title>
        <Space>
          <span style={{ color: "#fff" }}>👤 {localStorage.getItem("username")}</span>
          <Button
            type="text" icon={<LogoutOutlined />} style={{ color: "#fff" }}
            onClick={() => { localStorage.clear(); navigate("/login"); }}
          >
            退出
          </Button>
        </Space>
      </Header>

      <Content style={{ padding: 24 }}>
        <Card
          title="我的知识库"
          extra={
            <Button type="primary" icon={<PlusOutlined />} onClick={() => setCreateModalOpen(true)}>
              创建知识库
            </Button>
          }
        >
          <Table
            columns={kbColumns}
            dataSource={kbs}
            rowKey="id"
            loading={loading}
            pagination={{ pageSize: 20 }}
            locale={{ emptyText: "暂无知识库，点击右上角创建一个吧" }}
          />
        </Card>
      </Content>

      {/* 创建知识库弹窗 */}
      <Modal
        title="创建知识库"
        open={createModalOpen}
        onCancel={() => setCreateModalOpen(false)}
        onOk={() => form.submit()}
      >
        <Form form={form} layout="vertical" onFinish={handleCreate}>
          <Form.Item name="name" label="名称" rules={[{ required: true }]}>
            <Input placeholder="如：公司规章制度" />
          </Form.Item>
          <Form.Item name="description" label="描述">
            <Input.TextArea rows={3} placeholder="知识库的用途说明" />
          </Form.Item>
          <Form.Item name="chunk_size" label="分块大小" initialValue={500}>
            <InputNumber min={100} max={2000} style={{ width: "100%" }} />
          </Form.Item>
        </Form>
      </Modal>

      {/* 文档管理弹窗 */}
      <Modal
        title={`文档管理 - ${currentKB?.name || ""}`}
        open={uploadModalOpen}
        onCancel={() => { setUploadModalOpen(false); fetchKBs(); }}
        width={720}
        footer={null}
      >
        <Dragger
          accept=".pdf,.docx,.md,.txt"
          showUploadList={false}
          beforeUpload={(file) => { handleUpload(file); return false; }}
        >
          <p className="ant-upload-drag-icon"><InboxOutlined /></p>
          <p className="ant-upload-text">点击或拖拽文件上传</p>
          <p className="ant-upload-hint">支持 PDF、Word、Markdown、TXT</p>
        </Dragger>

        <Table
          style={{ marginTop: 16 }}
          columns={docColumns}
          dataSource={docs}
          rowKey="id"
          loading={docsLoading}
          size="small"
          pagination={{ pageSize: 10 }}
          locale={{ emptyText: "暂无文档" }}
        />
      </Modal>
    </Layout>
  );
}
