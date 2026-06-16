import React, { useEffect, useState, useMemo } from "react";
import { Handle, Position, useReactFlow, useUpdateNodeInternals, useNodes, useEdges } from "reactflow";
import { LuDownload } from "react-icons/lu";
import { TfiText } from "react-icons/tfi";
import { BsFileEarmarkText, BsFileEarmarkSpreadsheet, BsFileEarmarkWord } from "react-icons/bs";
import NodeOptionsMenu from "./NodeOptionsMenu";
import ReactMarkdown from 'react-markdown';

const inputHandles = ["textInput"];

const OutputNode = ({ id, data, selected }) => {
  const [formValues, setFormValues] = useState(data.formValues || {});
  const [downloading, setDownloading] = useState(false);
  
  const { setNodes, setEdges } = useReactFlow();
  const updateNodeInternals = useUpdateNodeInternals();
  const nodes = useNodes();
  const edges = useEdges();
  const selectedModel = data.selectedModel || { id: "text-output", name: "Text Output" };
  
  const [connectedInputs, setConnectedInputs] = useState({});

  useEffect(() => {
    updateNodeInternals(id);
  }, [id, updateNodeInternals]);

  useEffect(() => {
    const inputs = {};
    inputHandles.forEach((h) => {
      inputs[h] = edges.some(
        (e) => e.target === id && e.targetHandle === h
      );
    });
    setConnectedInputs(inputs);
  }, [edges, id]);

  const handleDeleteNode = () => {
    if (window.confirm(`Are you sure you want to delete this ${id} node?`)) {
      setNodes((nds) => nds.filter((n) => n.id !== id));
      setEdges((eds) => eds.filter((e) => e.source !== id && e.target !== id));
    };
  };

  const sourceNode = useMemo(() => {
    const edge = edges.find((e) => e.target === id && e.targetHandle === "textInput");
    if (!edge) return null;
    return nodes.find((n) => n.id === edge.source);
  }, [edges, nodes, id]);

  const currentContent = useMemo(() => {
    if (!sourceNode) return "";
    const sourceData = sourceNode.data || {};
    if (sourceData.viewingOutput !== undefined && sourceData.viewingOutput !== null) {
      return sourceData.viewingOutput;
    }
    const outputs = sourceData.outputs || [];
    if (outputs.length > 0) {
      return outputs[0]?.value || "";
    }
    return sourceData.resultUrl || "";
  }, [sourceNode]);

  const handleDownload = () => {
    if (!currentContent) return;
    setDownloading(true);
    
    let extension = "txt";
    let mimeType = "text/plain;charset=utf-8";
    let contentToDownload = currentContent;
    
    if (selectedModel.id === "markdown-output") {
      extension = "md";
      mimeType = "text/markdown;charset=utf-8";
    } else if (selectedModel.id === "spreadsheet-output") {
      extension = "csv";
      mimeType = "text/csv;charset=utf-8";
      // Add UTF-8 BOM so Excel and other spreadsheet editors parse accents correctly
      contentToDownload = "\ufeff" + currentContent;
    } else if (selectedModel.id === "document-output") {
      extension = "doc";
      mimeType = "application/msword;charset=utf-8";
    }
    
    const blob = new Blob([contentToDownload], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `output_${id.replace(/^\D+/g, "")}.${extension}`;
    document.body.appendChild(a);
    a.click();
    
    setTimeout(() => {
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      setDownloading(false);
    }, 100);
  };

  const renderIcon = () => {
    if (selectedModel.id === "markdown-output") return <BsFileEarmarkText size={14} />;
    if (selectedModel.id === "spreadsheet-output") return <BsFileEarmarkSpreadsheet size={14} />;
    if (selectedModel.id === "document-output") return <BsFileEarmarkWord size={14} />;
    return <TfiText size={14} />;
  };

  return (
    <div 
      style={{ minHeight: 280 }} 
      className={`
        nowheel group flex flex-col flex-1 w-80 
        rounded-2xl border-2 relative transition-all duration-300 ease-in-out 
        ${selected 
          ? "border-blue-600 shadow-[0_0_25px_rgba(37,99,235,0.3)] scale-[1.02] ring-1 ring-blue-500/20" 
          : "border-zinc-800 hover:border-zinc-700 shadow-lg"} 
        bg-[#0c0d0f]/95 backdrop-blur-sm
      `}
    >
      <div className="flex items-center gap-2 absolute -top-5 left-0">
        <h3 className="text-zinc-400 text-[10px] font-medium tracking-wider uppercase">
          Output {id.replace(/^\D+/g, "")}
        </h3>
      </div>
      
      <div className="flex flex-col h-full">
        <div className="flex items-center justify-between bg-gradient-to-r from-[#151618] to-[#1c1e21] rounded-t-2xl border-b border-zinc-800 py-2 px-3">
          <div className="flex items-center gap-2.5">
            <div className={`p-1.5 rounded-lg ${selected ? "bg-blue-600 text-white" : "bg-zinc-800 text-zinc-400"} transition-colors`}>
              {renderIcon()}
            </div>
            <h3 className="text-xs font-bold text-zinc-100">
              {selectedModel.name}
            </h3>
          </div>
          <div className="flex gap-2 items-center">
            <button 
              onClick={handleDownload}
              disabled={!currentContent || downloading}
              className="px-2 py-1 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:bg-zinc-600 text-white text-[10px] rounded flex items-center gap-1 transition-colors"
            >
              <LuDownload size={12}/> Download
            </button>
            <NodeOptionsMenu 
              nodeId={id}
              onDuplicate={data.duplicateNode}
              onDelete={handleDeleteNode}
            />
          </div>
        </div>

        <div className="flex-1 w-full p-2 overflow-y-auto bg-black/20 custom-scrollbar max-h-96 min-h-[220px]">
          {currentContent ? (
            selectedModel.id === "markdown-output" ? (
              <div className="text-xs text-zinc-300 leading-relaxed prose prose-invert prose-sm">
                <ReactMarkdown>{currentContent}</ReactMarkdown>
              </div>
            ) : (
              <pre className="text-xs text-zinc-300 whitespace-pre-wrap font-mono">
                {currentContent}
              </pre>
            )
          ) : (
            <div className="flex flex-col items-center justify-center h-full text-zinc-500 gap-2 opacity-50">
              <LuDownload size={32} />
              <span className="text-[10px] italic">Content will appear here</span>
            </div>
          )}
        </div>
      </div>

      <Handle  
        type="target" 
        position={Position.Left} 
        id="textInput" 
        style={{ 
          top: 100,
          width: 14,
          height: 14,
          transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
        }}  
        className={`
          !rounded-full !border-[3px] !left-[-8px] transition-all
          ${connectedInputs.textInput 
            ? '!bg-blue-500 !border-zinc-900 shadow-[0_0_15px_rgba(59,130,246,0.8)]' 
            : '!bg-zinc-900 !border-blue-500/50 hover:!border-blue-500 shadow-sm'
          }
        `}
        data-type="blue"
      />
      <p 
        className={`absolute -left-12 top-[100px] text-[10px] font-bold tracking-tight text-blue-500 transition-all duration-300 ${
          data.activeHandleColor === "blue" 
            ? "opacity-100 translate-x-0" 
            : "opacity-0 -translate-x-1 group-hover:opacity-100 group-hover:translate-x-0"
        }`}
      > 
        INPUT 
      </p>
    </div>
  );
};

export default OutputNode;
