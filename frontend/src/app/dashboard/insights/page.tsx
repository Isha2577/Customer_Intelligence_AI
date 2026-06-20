'use client';

import React, { useState, useEffect } from 'react';
import { useSearchParams, useRouter } from 'next/navigation';
import { motion } from 'framer-motion';

const API_URL = 'http://localhost:8000';

interface Segment {
  name: string;
  size: number;
  description: string;
}

interface Insight {
  title: string;
  description: string;
  score: number;
}

interface AnalysisResults {
  status: string;
  segments: Segment[];
  insights: Insight[];
}

export default function InsightsPage() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const datasetId = searchParams.get('dataset_id');

  const [results, setResults] = useState<AnalysisResults | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!datasetId) {
      router.push('/dashboard/datasets');
      return;
    }

    const fetchStatus = async () => {
      try {
        const res = await fetch(`${API_URL}/analysis/${datasetId}/results`);
        if (!res.ok) {
          throw new Error('Failed to fetch results');
        }
        const data = await res.json();
        setResults(data);
        
        if (data.status === 'completed' || data.status === 'failed') {
          setLoading(false);
        }
      } catch (err: any) {
        setError(err.message || 'Error fetching analysis results');
        setLoading(false);
      }
    };

    fetchStatus();
    // Poll every 3 seconds if not completed
    const intervalId = setInterval(() => {
      if (loading) {
        fetchStatus();
      }
    }, 3000);

    return () => clearInterval(intervalId);
  }, [datasetId, loading, router]);

  if (error) {
    return (
      <div className="p-8 max-w-7xl mx-auto space-y-8">
        <h1 className="text-4xl font-extrabold text-white mb-2">Analysis Error</h1>
        <p className="text-red-400">{error}</p>
        <button onClick={() => router.push('/dashboard/datasets')} className="mt-4 px-4 py-2 bg-gray-800 text-white rounded">Back to Datasets</button>
      </div>
    );
  }

  if (loading || !results || (results.status !== 'completed' && results.status !== 'failed')) {
    return (
      <div className="p-8 max-w-7xl mx-auto space-y-8 flex flex-col items-center justify-center min-h-[50vh]">
        <div className="w-16 h-16 border-4 border-brand-accent border-t-transparent rounded-full animate-spin"></div>
        <h2 className="text-2xl font-bold text-white mt-4">Generating Customer Insights...</h2>
        <p className="text-gray-400">Our AI models are segmenting your data and finding hidden patterns. This may take a few moments.</p>
      </div>
    );
  }

  if (results.status === 'failed') {
    return (
      <div className="p-8 max-w-7xl mx-auto space-y-8">
        <h1 className="text-4xl font-extrabold text-white mb-2">Analysis Failed</h1>
        <p className="text-red-400">The pipeline encountered an error processing your dataset.</p>
        <button onClick={() => router.push('/dashboard/datasets')} className="mt-4 px-4 py-2 bg-gray-800 text-white rounded hover:bg-gray-700 transition">Back to Datasets</button>
      </div>
    );
  }

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-8">
      <div className="flex justify-between items-end">
        <div>
          <h1 className="text-4xl font-extrabold tracking-tight text-white mb-2">Customer Insights</h1>
          <p className="text-gray-400">Auto-generated segments and actionable insights from your latest dataset.</p>
        </div>
        <button 
          onClick={() => router.push('/dashboard/datasets')}
          className="bg-gray-800 hover:bg-gray-700 text-white px-5 py-2 rounded-lg font-medium transition-colors border border-gray-700 shadow-md"
        >
          Back to Datasets
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <motion.div initial={{ y: 20, opacity: 0 }} animate={{ y: 0, opacity: 1 }} className="glass p-6 rounded-2xl border border-gray-700 shadow-xl shadow-brand-accent/5">
          <h2 className="text-2xl font-bold text-gray-200 mb-6 flex items-center gap-2">
            <svg className="w-6 h-6 text-brand-accent" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 3.055A9.001 9.001 0 1020.945 13H11V3.055z" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M20.488 9H15V3.512A9.025 9.025 0 0120.488 9z" /></svg>
            Customer Segments
          </h2>
          <div className="space-y-4">
            {results.segments.map((s, i) => (
              <div key={i} className="bg-gray-800/50 p-5 rounded-xl border border-gray-700/50 hover:border-brand-accent/30 transition shadow-inner">
                <div className="flex justify-between items-center mb-2">
                  <h3 className="text-lg font-semibold text-gray-200">{s.name}</h3>
                  <span className="text-brand-accent font-bold px-3 py-1 bg-brand-accent/10 rounded-full text-sm">{s.size} Users</span>
                </div>
                <p className="text-gray-400 text-sm leading-relaxed">{s.description}</p>
              </div>
            ))}
            {results.segments.length === 0 && <p className="text-gray-500">No segments identified.</p>}
          </div>
        </motion.div>

        <motion.div initial={{ y: 20, opacity: 0 }} animate={{ y: 0, opacity: 1 }} transition={{ delay: 0.1 }} className="glass p-6 rounded-2xl border border-gray-700 shadow-xl shadow-brand-success/5">
          <h2 className="text-2xl font-bold text-gray-200 mb-6 flex items-center gap-2">
            <svg className="w-6 h-6 text-brand-success" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" /></svg>
            Actionable Insights
          </h2>
          <div className="space-y-4">
            {results.insights.map((insight, i) => (
              <div key={i} className="bg-gray-800/50 p-5 rounded-xl border border-gray-700/50 flex flex-col gap-2 hover:border-brand-success/30 transition shadow-inner">
                <div className="flex justify-between items-start">
                  <h3 className="text-lg font-semibold text-gray-200">{insight.title}</h3>
                  <span className={`text-xs px-2 py-1 rounded-full bg-opacity-20 font-medium ${insight.score >= 0.9 ? 'text-green-400 bg-green-400/10' : 'text-yellow-400 bg-yellow-400/10'}`}>Score: {(insight.score * 10).toFixed(1)}/10</span>
                </div>
                <p className="text-gray-400 text-sm leading-relaxed">{insight.description}</p>
              </div>
            ))}
            {results.insights.length === 0 && <p className="text-gray-500">No insights identified.</p>}
          </div>
        </motion.div>
      </div>
    </div>
  );
}
