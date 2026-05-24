"use client"

import React from "react";
import { ReactFlowProvider } from "reactflow";
import NodeFlow from "./components/NodeFlow";
import axios from "axios";

if (typeof window !== "undefined") {
  axios.interceptors.request.use((config) => {
    if (config.url && config.url.startsWith("/api/")) {
      if (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1") {
        config.url = `http://${window.location.hostname}:8001${config.url}`;
      }
    }
    return config;
  }, (error) => {
    return Promise.reject(error);
  });
}

export default function Home({ initialNodeSchemas, initialWorkflowData }) {
  return (
    <div className="flex flex-col items-center justify-center h-screen w-full">
      <ReactFlowProvider>
        <NodeFlow 
          initialNodeSchemas={initialNodeSchemas} 
          initialWorkflowData={initialWorkflowData} 
        />
      </ReactFlowProvider>
    </div>
  );
}
