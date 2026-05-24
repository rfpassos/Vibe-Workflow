"use client"

import React from 'react'
import { WorkflowBuilder } from "workflow-builder"
import "reactflow/dist/style.css"
import "workflow-builder/dist/tailwind.css";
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

const WorkflowBuilderClient = ({ initialWorkflowData, initialNodeSchemas }) => {
  return (
    <WorkflowBuilder 
      initialWorkflowData={initialWorkflowData} 
      initialNodeSchemas={initialNodeSchemas} 
    />
  )
}

export default WorkflowBuilderClient;
