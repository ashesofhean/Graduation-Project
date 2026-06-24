import React from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { ConfigProvider, theme } from "antd";
import zhCN from "antd/locale/zh_CN";
import LoginPage from "./pages/LoginPage";
import KBListPage from "./pages/KBListPage";
import ChatPage from "./pages/ChatPage";

function AuthGuard({ children }: { children: React.ReactNode }) {
  const token = localStorage.getItem("access_token");
  if (!token) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <ConfigProvider
      locale={zhCN}
      theme={{
        algorithm: theme.defaultAlgorithm,
        token: { colorPrimary: "#1677ff" },
      }}
    >
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/kbs"
            element={
              <AuthGuard>
                <KBListPage />
              </AuthGuard>
            }
          />
          <Route
            path="/chat/:convId"
            element={
              <AuthGuard>
                <ChatPage />
              </AuthGuard>
            }
          />
          <Route path="*" element={<Navigate to="/kbs" replace />} />
        </Routes>
      </BrowserRouter>
    </ConfigProvider>
  );
}
