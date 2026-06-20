'use client';

import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useRouter } from 'next/navigation';

// API Configuration
const API_URL = 'http://localhost:8000';

type PreviewRow = Record<string, any>;

interface DatasetResult {
  dataset_id: number;
  dataset_type: string;
  row_count: number;
  unique_entities: number;
  date_range: string | null;
  preview_rows: PreviewRow[];
}

interface DatasetItem {
  id: number;
  name: string;
  type: string;
  row_count: number;
  upload_date: string;
  analysis_status: string;
}

export default function DatasetsPage() {
  const router = useRouter();
  const [datasets, setDatasets] = useState<DatasetItem[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [lastUploaded, setLastUploaded] = useState<DatasetResult | null>(null);

  // Load datasets on mount
  useEffect(() => {
    fetchDatasets();
  }, []);

  const fetchDatasets = async () => {
    try {
      // Assuming tenant_id=1 for this demo integration
      const res = await fetch(`${API_URL}/datasets/?tenant_id=1`);
      if (res.ok) {
        const data = await res.json();
        setDatasets(data);
      }
    } catch (e) {
      console.error("Failed to fetch datasets", e);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!file.name.endsWith('.csv')) {
      setError("Only CSV files are allowed.");
      return;
    }

    setIsUploading(true);
    setError(null);
    setUploadProgress(10); // Fake initial progress
    setLastUploaded(null);

    const formData = new FormData();
    formData.append('file', file);
    // Passing tenant_id as a query param or formData. In the API it currently expects a query param by default.
    const uploadUrl = new URL(`${API_URL}/datasets/upload`);
    uploadUrl.searchParams.append('tenant_id', '1');

    try {
      setUploadProgress(40);
      const response = await fetch(uploadUrl.toString(), {
        method: 'POST',
        body: formData,
      });

      setUploadProgress(80);
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Failed to upload dataset.");
      }

      setLastUploaded(data);
      setUploadProgress(100);
      
      // Refresh the list after successful upload
      await fetchDatasets();
      
    } catch (err: any) {
      setError(err.message || "An unexpected error occurred.");
    } finally {
      setTimeout(() => {
        setIsUploading(false);
        setUploadProgress(0);
      }, 500);
    }
  };

  const handleRunAnalysis = async (datasetId: number) => {
    try {
      const res = await fetch(`${API_URL}/analysis/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ dataset_id: datasetId }),
      });
      if (res.ok) {
        // Redirect to insights page
        router.push(`/dashboard/insights?dataset_id=${datasetId}`);
      } else {
        const err = await res.json();
        alert(err.detail || "Failed to start analysis");
      }
    } catch (e) {
      alert("Error starting analysis.");
    }
  };

  const handleDelete = async (datasetId: number) => {
    try {
      const res = await fetch(`${API_URL}/datasets/${datasetId}`, {
        method: 'DELETE'
      });
      if (res.ok) {
        setDatasets(prev => prev.filter(d => d.id !== datasetId));
        if (lastUploaded?.dataset_id === datasetId) setLastUploaded(null);
      } else {
        alert("Failed to delete dataset.");
      }
    } catch (e) {
      console.error("Failed to delete dataset", e);
    }
  };

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-8">
      
      {/* Header */}
      <div className="flex justify-between items-end">
        <div>
          <h1 className="text-4xl font-extrabold tracking-tight text-white mb-2">Data Intelligence</h1>
          <p className="text-gray-400">Upload your raw customer data to automatically discover high-value micro-segments.</p>
        </div>
      </div>

      {/* Upload Dropzone */}
      <motion.div 
        initial={{ y: 20, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ duration: 0.5 }}
        className="glass rounded-2xl p-10 relative overflow-hidden group border-dashed border-gray-600 border-2 hover:border-brand-accent transition-colors"
      >
        <div className="absolute inset-0 bg-gradient-to-br from-brand-accent/5 to-purple-500/5 opacity-0 group-hover:opacity-100 transition-opacity"></div>
        <div className="relative z-10 flex flex-col items-center justify-center text-center space-y-4">
          <div className="w-16 h-16 rounded-full bg-brand-accent/20 flex items-center justify-center text-brand-accent group-hover:scale-110 transition-transform">
            <svg className="w-8 h-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
            </svg>
          </div>
          <div>
            <p className="text-xl font-semibold text-gray-200">Upload CSV Dataset</p>
            <p className="text-sm text-gray-400 mt-1">Drag and drop or click to browse files</p>
          </div>
          
          <div className="mt-4 opacity-0 h-0 group-hover:opacity-100 group-hover:h-auto overflow-hidden transition-all duration-300">
             <label className="bg-brand-accent hover:bg-brand-accent-hover text-white px-6 py-3 rounded-full font-medium cursor-pointer shadow-lg shadow-brand-accent/25 transition-all w-fit block mx-auto">
               Select File
               <input type="file" className="hidden" accept=".csv" onChange={handleFileUpload} disabled={isUploading} />
             </label>
          </div>
        </div>

        {/* Upload Progress Overlay */}
        <AnimatePresence>
          {isUploading && (
            <motion.div 
              initial={{ opacity: 0 }} 
              animate={{ opacity: 1 }} 
              exit={{ opacity: 0 }}
              className="absolute inset-0 z-20 bg-brand-card/90 backdrop-blur-sm flex flex-col items-center justify-center p-8"
            >
              <div className="w-full max-w-md bg-gray-800 rounded-full h-2 overflow-hidden mb-4">
                <motion.div 
                  className="bg-brand-accent h-full shadow-[0_0_15px_rgba(59,130,246,0.6)]"
                  initial={{ width: 0 }}
                  animate={{ width: `${uploadProgress}%` }}
                  transition={{ ease: "linear" }}
                />
              </div>
              <p className="text-brand-accent font-medium animate-pulse">Processing your data... ({uploadProgress}%)</p>
            </motion.div>
          )}
        </AnimatePresence>
      </motion.div>

      {/* Error Toast */}
      <AnimatePresence>
        {error && (
          <motion.div 
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            className="bg-brand-error/20 border border-brand-error/50 text-brand-error px-4 py-3 rounded-lg flex items-center justify-between"
          >
            <div className="flex items-center gap-2">
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
              <span>{error}</span>
            </div>
            <button onClick={() => setError(null)} className="hover:text-white"><svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg></button>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Datasets List (Left Column, taking 1/3) */}
        <div className="lg:col-span-1 space-y-4">
          <h2 className="text-xl font-bold text-gray-200 border-b border-gray-800 pb-2">Your Datasets</h2>
          
          <div className="space-y-3">
            {datasets.map(dataset => (
              <div key={dataset.id} className="glass p-4 rounded-xl flex flex-col gap-3 group">
                <div className="flex justify-between items-start">
                  <div className="flex gap-3 items-center">
                    <div className="w-10 h-10 rounded-lg bg-gray-800 flex items-center justify-center border border-gray-700">
                      <svg className="w-5 h-5 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4m0 5c0 2.21-3.582 4-8 4s-8-1.79-8-4" />
                      </svg>
                    </div>
                    <div>
                      <p className="font-semibold text-gray-200 truncate max-w-[150px]" title={dataset.name}>{dataset.name}</p>
                      <div className="flex items-center gap-2 mt-1">
                        <span className={`text-[10px] uppercase font-bold px-2 py-0.5 rounded-full ${dataset.type === 'ecommerce' ? 'bg-orange-500/20 text-orange-400' : dataset.type === 'saas' ? 'bg-purple-500/20 text-purple-400' : 'bg-gray-700 text-gray-300'}`}>
                          {dataset.type}
                        </span>
                        <span className="text-xs text-gray-500">{dataset.row_count.toLocaleString()} rows</span>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="flex items-center justify-between mt-2 pt-3 border-t border-gray-800/50">
                  <div className="flex items-center gap-2 text-xs">
                    <div className={`w-2 h-2 rounded-full ${dataset.analysis_status === 'uploaded' ? 'bg-blue-400' : dataset.analysis_status === 'pending_analysis' || dataset.analysis_status === 'running' ? 'bg-yellow-400 animate-pulse' : dataset.analysis_status === 'completed' ? 'bg-green-400' : 'bg-red-500'}`}></div>
                    <span className={`text-gray-400 capitalize ${dataset.analysis_status === 'failed' ? 'text-red-400' : ''}`}>{dataset.analysis_status.replace('_', ' ')}</span>
                  </div>

                  <div className="flex items-center gap-2">
                    <button 
                      onClick={() => dataset.analysis_status === 'completed' ? router.push(`/dashboard/insights?dataset_id=${dataset.id}`) : handleRunAnalysis(dataset.id)}
                      disabled={dataset.analysis_status === 'pending_analysis' || dataset.analysis_status === 'running'}
                      className="text-xs font-semibold px-3 py-1.5 rounded bg-brand-accent/10 border border-brand-accent/20 text-brand-accent hover:bg-brand-accent hover:text-white transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      {dataset.analysis_status === 'completed' ? 'View Dashboard' : 'Run Analysis'}
                    </button>
                    <button 
                      onClick={() => handleDelete(dataset.id)}
                      className="text-xs font-semibold px-2 py-1.5 rounded bg-red-500/10 border border-red-500/20 text-red-500 hover:bg-red-500 hover:text-white transition-colors"
                      title="Delete Dataset"
                    >
                      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                      </svg>
                    </button>
                  </div>
                </div>
              </div>
            ))}

            {datasets.length === 0 && !isUploading && (
              <div className="text-center py-8 text-gray-500 border border-dashed border-gray-800 rounded-xl">
                No datasets yet. Upload one!
              </div>
            )}
          </div>
        </div>

        {/* Selected / Preview Area (Right Column, taking 2/3) */}
        <div className="lg:col-span-2">
          {lastUploaded ? (
            <motion.div 
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              className="glass rounded-xl p-6 h-full flex flex-col"
            >
              <div className="flex justify-between items-start mb-6">
                <div>
                  <h3 className="text-xl font-bold text-gray-100 flex items-center gap-2">
                    <svg className="w-6 h-6 text-brand-success" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                    Upload Successful!
                  </h3>
                  <p className="text-gray-400 text-sm mt-1">We parsed your file and detected its schema.</p>
                </div>
                <button 
                  onClick={() => handleRunAnalysis(lastUploaded.dataset_id)}
                  className="bg-brand-accent hover:bg-brand-accent-hover text-white px-5 py-2 rounded-lg font-medium shadow-lg shadow-brand-accent/20 transition-all flex items-center gap-2"
                >
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                  </svg>
                  Run Segmentation
                </button>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
                <div className="bg-gray-800/50 p-4 rounded-lg border border-gray-700/50 text-center">
                  <p className="text-gray-400 text-xs uppercase tracking-wider font-semibold mb-1">Detected Type</p>
                  <p className={`text-lg font-bold capitalize ${lastUploaded.dataset_type === 'ecommerce' ? 'text-orange-400' : lastUploaded.dataset_type === 'saas' ? 'text-purple-400' : 'text-gray-300'}`}>
                    {lastUploaded.dataset_type}
                  </p>
                </div>
                <div className="bg-gray-800/50 p-4 rounded-lg border border-gray-700/50 text-center">
                  <p className="text-gray-400 text-xs uppercase tracking-wider font-semibold mb-1">Total Rows</p>
                  <p className="text-lg font-bold text-gray-200">{lastUploaded.row_count.toLocaleString()}</p>
                </div>
                <div className="bg-gray-800/50 p-4 rounded-lg border border-gray-700/50 text-center">
                  <p className="text-gray-400 text-xs uppercase tracking-wider font-semibold mb-1">Unique Entities</p>
                  <p className="text-lg font-bold text-gray-200">{lastUploaded.unique_entities.toLocaleString()}</p>
                </div>
                <div className="bg-gray-800/50 p-4 rounded-lg border border-gray-700/50 text-center">
                  <p className="text-gray-400 text-xs uppercase tracking-wider font-semibold mb-1">Date Range</p>
                  <p className="text-sm font-bold text-gray-200 mt-1 truncate" title={lastUploaded.date_range || 'N/A'}>
                    {lastUploaded.date_range || 'N/A'}
                  </p>
                </div>
              </div>

              <div className="flex-1 overflow-hidden flex flex-col min-h-[300px]">
                <h4 className="text-sm font-semibold text-gray-300 mb-3 border-b border-gray-700 pb-2">Data Preview (Rows 1-{lastUploaded.preview_rows.length})</h4>
                <div className="flex-1 overflow-auto rounded-lg border border-gray-800 rounded-t-lg">
                  <table className="min-w-full divide-y divide-gray-800 text-left text-sm">
                    <thead className="bg-gray-900/80 sticky top-0 backdrop-blur-sm shadow-md">
                      <tr>
                        {Object.keys(lastUploaded.preview_rows[0] || {}).map((key) => (
                          <th key={key} className="px-4 py-3 font-medium text-gray-400 capitalize whitespace-nowrap">
                            {key.replace(/_/g, ' ')}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-800/50 bg-brand-card/30">
                      {lastUploaded.preview_rows.map((row, idx) => (
                        <tr key={idx} className="hover:bg-gray-800/30 transition-colors">
                          {Object.values(row).map((val, i) => (
                            <td key={i} className="px-4 py-2.5 text-gray-300 whitespace-nowrap overflow-hidden text-ellipsis max-w-[200px]" title={String(val)}>
                              {String(val)}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </motion.div>
          ) : (
            <div className="h-full border border-dashed border-gray-800 rounded-xl flex items-center justify-center text-gray-500 bg-gray-900/20">
              <div className="text-center max-w-sm">
                <svg className="w-12 h-12 text-gray-700 mx-auto mb-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M9 13h6m-3-3v6m5 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                <p>Upload a dataset to see deep automatic schema detection, metadata extraction, and data preview down here.</p>
              </div>
            </div>
          )}
        </div>

      </div>
    </div>
  );
}
