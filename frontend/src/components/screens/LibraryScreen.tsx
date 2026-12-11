"use client";

import React, { useEffect, useRef, useState } from "react";
import { BookOpen, CheckCircle2, Database, Download, ExternalLink, FileUp, Loader2, Lock, PlusCircle, RefreshCw, Search, ShieldCheck, Sparkles } from "lucide-react";
import { useApp } from "@/context/AppContext";
import { apiFetch, API_BASE } from "@/lib/api";

interface LibraryProduct {
  id: string;
  product_name: string;
  brand_names: string[];
  formulation: string;
  active_ingredients: string[];
  concentration: string;
  toxicity_band: string;
  record_status: string;
  verified_at: string;
  is_demo: boolean;
  source: {
    id: string;
    publisher: string;
    document_title: string;
    document_url?: string;
    checked_at: string;
  };
  approved_uses: Array<{
    id: string;
    crop: string;
    crop_kn: string;
    pest: string;
    pest_kn: string;
    dosage_value: number | null;
    dosage_unit: string | null;
    phi_days: number | null;
    is_prohibited: boolean;
  }>;
}

export function LibraryScreen() {
  const {
    lang,
    setConfirmedProduct,
    setScreen,
    isOffline,
    offlineBundle,
    demoMode,
    showToast,
  } = useApp();

  const [search, setSearch] = useState("");
  const [sourceFilter, setSourceFilter] = useState<"all" | "official" | "demo">("all");
  const [visibleLimit, setVisibleLimit] = useState(40);
  const [products, setProducts] = useState<LibraryProduct[]>([]);
  const [kbStatus, setKbStatus] = useState<{
    production_strict_mode: boolean;
    official_verified_products: number;
    official_verified_uses: number;
    demo_reference_products: number;
    official_sources: Array<{
      id: string;
      document_title: string;
      document_url: string;
      publication_date: string;
      checked_at: string;
    }>;
  } | null>(null);
  const [cibrcSyncLoading, setCibrcSyncLoading] = useState(false);
  const [showAdmin, setShowAdmin] = useState(false);
  const [adminToken, setAdminToken] = useState("");
  const [newProdName, setNewProdName] = useState("");
  const [newFormulation, setNewFormulation] = useState("");
  const [newActive, setNewActive] = useState("");
  const [newConc, setNewConc] = useState("");
  const [newManufacturer, setNewManufacturer] = useState("");
  const [newReg, setNewReg] = useState("");
  const ingestFileRef = useRef<HTMLInputElement>(null);
  const [ingestFile, setIngestFile] = useState<File | null>(null);
  const [ingestText, setIngestText] = useState("");
  const [ingestLoading, setIngestLoading] = useState(false);
  const [commitLoading, setCommitLoading] = useState(false);
  const [ingestPreview, setIngestPreview] = useState<{
    extractor_used: string;
    used_llm: boolean;
    ai_model: string;
    publisher: string;
    document_title: string;
    document_url: string;
    publication_date: string;
    document_version: string;
    products: Array<{
      product_name: string;
      brand_names: string[];
      formulation: string;
      active_ingredients: string[];
      concentration: string;
      toxicity_band: string;
      approved_uses: Array<{
        crop: string;
        pest: string;
        dosage_value: number | null;
        dosage_unit: string | null;
        phi_days: number | null;
        is_prohibited: boolean;
      }>;
      ppe: string[];
      first_aid: string[];
    }>;
  } | null>(null);
  const [stagingItems, setStagingItems] = useState<
    Array<{
      id: string;
      product_name: string;
      formulation: string;
      crop: string | null;
      pest: string | null;
      web_summary: string | null;
      status: string;
    }>
  >([]);

  const loadStaging = async () => {
    if (!adminToken.trim() || isOffline) return;
    try {
      const res = await apiFetch<{ items: typeof stagingItems }>("/api/admin/staging", {
        headers: { "X-Admin-Token": adminToken },
      });
      setStagingItems(res.items || []);
    } catch {
      // Ignore unauthorized until valid token typed
    }
  };

  const approveStagingItem = async (id: string) => {
    try {
      await apiFetch(`/api/admin/staging/${id}/approve`, {
        method: "POST",
        headers: { "X-Admin-Token": adminToken },
      });
      showToast("Promoted staging product to verified database.");
      loadStaging();
      loadProducts();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Approval failed");
    }
  };

  const loadSampleBulletin = async () => {
    try {
      const res = await apiFetch<{ sample_text: string }>("/api/admin/ingest-sample", {
        headers: { "X-Admin-Token": adminToken || "demo-admin-token" },
      });
      if (!adminToken) setAdminToken("demo-admin-token");
      setIngestText(res.sample_text);
      setIngestFile(null);
      setIngestPreview(null);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Enter valid X-Admin-Token first");
    }
  };

  const runIngestExtract = async () => {
    if (!adminToken.trim()) {
      showToast("Enter X-Admin-Token first (dev default: demo-admin-token)");
      return;
    }
    if (!ingestFile && !ingestText.trim()) {
      showToast("Upload a .pdf/.txt file or paste/load sample CIB&RC text.");
      return;
    }
    setIngestLoading(true);
    try {
      const fd = new FormData();
      if (ingestFile) fd.append("file", ingestFile);
      if (ingestText.trim()) fd.append("raw_text", ingestText.trim());
      const res = await apiFetch<NonNullable<typeof ingestPreview>>("/api/admin/ingest-document", {
        method: "POST",
        headers: { "X-Admin-Token": adminToken },
        body: fd,
      });
      setIngestPreview(res);
      showToast(`Extracted ${res.products.length} product(s) for review.`);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "PDF extraction failed");
    } finally {
      setIngestLoading(false);
    }
  };

  const commitIngest = async () => {
    if (!ingestPreview || !adminToken.trim()) return;
    setCommitLoading(true);
    try {
      const res = await apiFetch<{ products_imported: number; approved_uses_imported: number }>(
        "/api/admin/ingest-commit",
        {
          method: "POST",
          headers: { "X-Admin-Token": adminToken },
          body: JSON.stringify({
            publisher: ingestPreview.publisher,
            document_title: ingestPreview.document_title,
            document_url: ingestPreview.document_url,
            publication_date: ingestPreview.publication_date,
            document_version: ingestPreview.document_version,
            products: ingestPreview.products,
          }),
        }
      );
      showToast(`Imported ${res.products_imported} products & ${res.approved_uses_imported} crop uses into DB!`);
      setIngestPreview(null);
      setIngestFile(null);
      setIngestText("");
      loadProducts();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Commit failed");
    } finally {
      setCommitLoading(false);
    }
  };

  const loadKbStatus = async () => {
    if (isOffline) return;
    try {
      const res = await apiFetch<NonNullable<typeof kbStatus>>("/api/kb-status");
      setKbStatus(res);
    } catch {
      // Ignore gracefully when offline
    }
  };

  const triggerCibrcSync = async () => {
    if (!adminToken.trim()) {
      showToast("Enter X-Admin-Token first (dev default: demo-admin-token)");
      return;
    }
    setCibrcSyncLoading(true);
    try {
      const res = await apiFetch<{ total_products_upserted: number; total_uses_upserted: number; errors: string[] }>(
        "/api/admin/sync-cibrc",
        {
          method: "POST",
          headers: { "X-Admin-Token": adminToken },
        }
      );
      showToast(
        `Synced ${res.total_products_upserted} official CIB&RC products & ${res.total_uses_upserted} crop uses!`
      );
      await Promise.all([loadProducts(), loadKbStatus()]);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "CIB&RC portal sync failed");
    } finally {
      setCibrcSyncLoading(false);
    }
  };

  const downloadPostgresSql = async () => {
    if (!adminToken.trim()) {
      showToast("Enter X-Admin-Token first (dev default: demo-admin-token)");
      return;
    }
    try {
      const resp = await fetch(`${API_BASE}/api/admin/export-postgres`, {
        headers: { "X-Admin-Token": adminToken },
      });
      if (!resp.ok) throw new Error("Export authorization failed");
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "krishikavach_postgres.sql";
      a.click();
      URL.revokeObjectURL(url);
      showToast("Downloaded PostgreSQL schema & verified records (.sql)");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "PostgreSQL export failed");
    }
  };

  const createSqliteBackup = async () => {
    if (!adminToken.trim()) {
      showToast("Enter X-Admin-Token first (dev default: demo-admin-token)");
      return;
    }
    try {
      const res = await apiFetch<{ backup_file: string }>("/api/admin/backup", {
        method: "POST",
        headers: { "X-Admin-Token": adminToken },
      });
      showToast(`Backup created: ${res.backup_file}`);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Backup failed");
    }
  };

  const loadProducts = async () => {
    if (isOffline && offlineBundle) {
      setProducts(
        offlineBundle.products.map((p) => ({
          ...p,
          toxicity_band:
            offlineBundle.safety_information.find((s) => s.product_id === p.id)?.toxicity_band || "Unknown",
          source: {
            id: p.source_id,
            publisher: "Offline Cache",
            document_title: "Cached Verified Reference",
            checked_at: offlineBundle.synced_at.slice(0, 10),
          },
          approved_uses: offlineBundle.approved_uses.filter((u) => u.product_id === p.id),
        }))
      );
      return;
    }

    try {
      const res = await apiFetch<{ products: LibraryProduct[] }>(
        `/api/products?include_demo=${demoMode}&search=${encodeURIComponent(search)}`
      );
      setProducts(res.products);
    } catch {
      // Fallback gracefully
    }
  };

  useEffect(() => {
    loadProducts();
    loadKbStatus();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [search, demoMode, isOffline]);

  const filteredProducts = products.filter((p) => {
    if (sourceFilter === "official") return !p.is_demo;
    if (sourceFilter === "demo") return p.is_demo;
    return true;
  });
  const shownProducts = filteredProducts.slice(0, visibleLimit);

  const selectForVerification = (p: LibraryProduct) => {
    setConfirmedProduct({
      productId: p.id,
      productName: p.product_name,
      formulation: p.formulation,
      activeIngredients: p.active_ingredients,
      concentration: p.concentration,
      farmerConfirmed: true,
      isDemo: p.is_demo,
      matchStatus: "EXACT_MATCH",
    });
    setScreen("verify");
  };

  const toggleStatus = async (p: LibraryProduct) => {
    const nextStatus = p.record_status === "VERIFIED" ? "OUTDATED" : "VERIFIED";
    try {
      await apiFetch(`/api/admin/products/${p.id}`, {
        method: "PATCH",
        headers: { "X-Admin-Token": adminToken },
        body: JSON.stringify({ record_status: nextStatus }),
      });
      showToast(`Updated ${p.product_name} to ${nextStatus}`);
      loadProducts();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Admin action failed");
    }
  };

  const addProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/api/admin/products", {
        method: "POST",
        headers: { "X-Admin-Token": adminToken },
        body: JSON.stringify({
          product_name: newProdName,
          formulation: newFormulation,
          active_ingredients: [newActive],
          concentration: newConc,
          manufacturer: newManufacturer,
          registration_information: newReg,
          source_id: "src-cibrc-demo-01",
          record_status: "VERIFIED",
          is_demo: false,
        }),
      });
      showToast("Verified product added.");
      setNewProdName("");
      setNewFormulation("");
      setNewActive("");
      setNewConc("");
      setNewManufacturer("");
      setNewReg("");
      loadProducts();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Admin authorization failed");
    }
  };

  return (
    <div className="space-y-4">
      <div className="bg-white rounded-3xl p-4 sm:p-5 border border-stone-200 shadow-sm space-y-3">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <BookOpen className="w-5 h-5 text-[#174D35]" />
            <h1 className="text-lg font-extrabold text-[#174D35]">
              {lang === "kn" ? "ಪರಿಶೀಲಿತ ಔಷಧಿ ಪಟ್ಟಿ" : "Verified Product Library"}
            </h1>
          </div>
          <button
            onClick={() => setShowAdmin((v) => !v)}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl bg-stone-100 hover:bg-stone-200 text-xs font-bold text-stone-800"
          >
            <Lock className="w-3.5 h-3.5" />
            {lang === "kn" ? "ಆಡಳಿತ (Admin)" : "Admin Tools"}
          </button>
        </div>

        <div className="relative">
          <Search className="w-4 h-4 text-stone-400 absolute left-3.5 top-3" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setVisibleLimit(40);
            }}
            placeholder={lang === "kn" ? "ಔಷಧಿ ಹೆಸರು ಅಥವಾ ರಾಸಾಯನಿಕ ಹುಡುಕಿ..." : "Search product, brand, or active ingredient..."}
            className="w-full rounded-2xl border border-stone-300 pl-10 pr-3 py-2.5 text-sm"
          />
        </div>

        {/* Official CIB&RC vs Demo Filter & Real-Time KB Counts */}
        <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
          <div className="flex flex-wrap gap-1.5">
            {(
              [
                { id: "all", label: lang === "kn" ? "ಎಲ್ಲಾ" : `All (${products.length})` },
                {
                  id: "official",
                  label:
                    lang === "kn"
                      ? `ಅಧಿಕೃತ CIB&RC (${products.filter((x) => !x.is_demo).length})`
                      : `Official CIB&RC (${products.filter((x) => !x.is_demo).length})`,
                },
                {
                  id: "demo",
                  label:
                    lang === "kn"
                      ? `ಡೆಮೊ (${products.filter((x) => x.is_demo).length})`
                      : `Demo (${products.filter((x) => x.is_demo).length})`,
                },
              ] as const
            ).map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => {
                  setSourceFilter(tab.id);
                  setVisibleLimit(40);
                }}
                className={`px-3 py-1.5 rounded-full text-xs font-bold transition-colors ${
                  sourceFilter === tab.id
                    ? "bg-[#174D35] text-white"
                    : "bg-stone-100 text-stone-700 hover:bg-stone-200"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
          {kbStatus && kbStatus.official_verified_products > 0 && (
            <span className="text-[11px] font-semibold text-emerald-800 bg-emerald-50 border border-emerald-200 px-2.5 py-1 rounded-full">
              {kbStatus.official_verified_uses} Official PPQS Approved Uses
            </span>
          )}
        </div>
      </div>

      {/* Authorised Administrator Panel */}
      {showAdmin && (
        <section className="bg-stone-900 text-stone-100 rounded-3xl p-4 sm:p-5 space-y-3">
          <div className="flex items-center gap-2 font-bold text-sm text-emerald-300">
            <ShieldCheck className="w-4 h-4" />
            <span>Authorised Knowledge Base Admin</span>
          </div>
          <div className="flex gap-2">
            <input
              type="password"
              value={adminToken}
              onChange={(e) => setAdminToken(e.target.value)}
              placeholder="Enter X-Admin-Token (dev default: demo-admin-token)"
              className="flex-1 rounded-xl bg-stone-800 border border-stone-700 px-3 py-2 text-xs text-white"
            />
            <button
              type="button"
              onClick={loadStaging}
              className="px-3 py-2 rounded-xl bg-stone-700 hover:bg-stone-600 text-xs font-bold text-white"
            >
              Load Queue
            </button>
          </div>

          {/* One-Click Official Govt Portal Sync & Production PostgreSQL Export */}
          <div className="rounded-2xl bg-stone-800/90 border border-emerald-500/40 p-3 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="text-xs font-bold text-emerald-300">
                Official Govt of India PPQS Sync &amp; PostgreSQL Migration
              </div>
              {kbStatus && (
                <span className="text-[11px] text-stone-300">
                  Strict Mode: {kbStatus.production_strict_mode ? "ON" : "OFF"}
                </span>
              )}
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={triggerCibrcSync}
                disabled={cibrcSyncLoading}
                className="px-3 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 disabled:opacity-60 text-xs font-bold text-white inline-flex items-center gap-1.5"
              >
                {cibrcSyncLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <RefreshCw className="w-3.5 h-3.5" />}
                Sync Official CIB&amp;RC PDFs (ppqs.gov.in)
              </button>
              <button
                type="button"
                onClick={downloadPostgresSql}
                className="px-3 py-2 rounded-xl bg-sky-700 hover:bg-sky-600 text-xs font-bold text-white inline-flex items-center gap-1.5"
              >
                <Download className="w-3.5 h-3.5" />
                Export PostgreSQL (.sql)
              </button>
              <button
                type="button"
                onClick={createSqliteBackup}
                className="px-3 py-2 rounded-xl bg-stone-700 hover:bg-stone-600 text-xs font-bold text-white inline-flex items-center gap-1.5"
              >
                <Database className="w-3.5 h-3.5" />
                Backup DB
              </button>
            </div>
          </div>
          {stagingItems.length > 0 && (
            <div className="space-y-1.5 pt-1">
              <div className="text-[11px] font-bold text-amber-300">
                Pending Web-Researched Queue ({stagingItems.filter((x) => x.status === "PENDING_ADMIN").length} pending)
              </div>
              {stagingItems.map((item) => (
                <div key={item.id} className="p-2.5 rounded-xl bg-stone-800 border border-stone-700 flex items-center justify-between gap-2 text-xs">
                  <div>
                    <div className="font-bold text-white">
                      {item.product_name} ({item.formulation})
                    </div>
                    <div className="text-[11px] text-stone-400">
                      {item.crop || "-"} • {item.status}
                    </div>
                  </div>
                  {item.status === "PENDING_ADMIN" && (
                    <button
                      type="button"
                      onClick={() => approveStagingItem(item.id)}
                      className="px-2.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-[11px] font-bold shrink-0"
                    >
                      Verify & Add
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* Official CIB&RC PDF / Leaflet Auto-Ingestor */}
          <div className="p-3.5 rounded-2xl bg-stone-800/90 border border-emerald-500/40 space-y-2.5">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-1.5 text-xs font-bold text-emerald-300">
                <Sparkles className="w-4 h-4" />
                <span>Official CIB&RC PDF / Leaflet Auto-Ingestor</span>
              </div>
              <button
                type="button"
                onClick={loadSampleBulletin}
                className="px-2.5 py-1 rounded-lg bg-emerald-900/70 hover:bg-emerald-800 text-[11px] font-bold text-emerald-200 border border-emerald-600/50"
              >
                Load Sample Leaflet
              </button>
            </div>

            <input
              ref={ingestFileRef}
              type="file"
              accept=".pdf,.txt,.csv"
              onChange={(e) => {
                const f = e.target.files?.[0] || null;
                setIngestFile(f);
                setIngestPreview(null);
              }}
              className="hidden"
            />

            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => ingestFileRef.current?.click()}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-stone-700 hover:bg-stone-600 text-xs font-bold text-white"
              >
                <FileUp className="w-3.5 h-3.5 text-emerald-300" />
                <span>{ingestFile ? ingestFile.name : "Upload .PDF / .TXT"}</span>
              </button>
              <button
                type="button"
                onClick={runIngestExtract}
                disabled={ingestLoading}
                className="flex-1 py-2 px-3 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white inline-flex items-center justify-center gap-1.5"
              >
                {ingestLoading && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                <span>{ingestLoading ? "Extracting Rules..." : "Extract Structured Preview"}</span>
              </button>
            </div>

            <textarea
              rows={3}
              value={ingestText}
              onChange={(e) => setIngestText(e.target.value)}
              placeholder="Or paste official CIB&RC / University pesticide table text here..."
              className="w-full rounded-xl bg-stone-900 border border-stone-700 px-3 py-2 text-[11px] text-stone-100"
            />

            {ingestPreview && (
              <div className="p-3 rounded-xl bg-stone-900 border border-emerald-600/50 space-y-2 text-xs">
                <div className="flex items-center justify-between text-[11px]">
                  <span className="font-bold text-emerald-300">
                    Preview: {ingestPreview.products.length} product(s) • {ingestPreview.ai_model}
                  </span>
                  <span className="text-stone-400">{ingestPreview.publication_date}</span>
                </div>
                <div className="text-[11px] text-stone-300">
                  {ingestPreview.publisher} — {ingestPreview.document_title}
                </div>
                <div className="space-y-1.5 max-h-52 overflow-y-auto">
                  {ingestPreview.products.map((prod, i) => (
                    <div key={i} className="p-2 rounded-lg bg-stone-800 border border-stone-700 space-y-1">
                      <div className="font-bold text-white">
                        {prod.product_name} ({prod.formulation}) • Band: {prod.toxicity_band}
                      </div>
                      <div className="text-[11px] text-stone-300 space-y-0.5">
                        {prod.approved_uses.map((u, ui) => (
                          <div key={ui}>
                            • {u.crop} ({u.pest}) —{" "}
                            {u.is_prohibited
                              ? "PROHIBITED"
                              : `${u.dosage_value ?? "?"} ${u.dosage_unit ?? ""} | PHI: ${u.phi_days ?? "Missing"}d`}
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
                <button
                  type="button"
                  onClick={commitIngest}
                  disabled={commitLoading || ingestPreview.products.length === 0}
                  className="w-full py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-stone-950 font-extrabold text-xs"
                >
                  {commitLoading
                    ? "Importing..."
                    : `Approve & Import ${ingestPreview.products.length} Product(s) to Verified DB`}
                </button>
              </div>
            )}
          </div>

          <form onSubmit={addProduct} className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
            <input
              required
              value={newProdName}
              onChange={(e) => setNewProdName(e.target.value)}
              placeholder="Product Name"
              className="rounded-xl bg-stone-800 border border-stone-700 px-3 py-2 text-white"
            />
            <input
              required
              value={newFormulation}
              onChange={(e) => setNewFormulation(e.target.value)}
              placeholder="Formulation (e.g. 25% WG)"
              className="rounded-xl bg-stone-800 border border-stone-700 px-3 py-2 text-white"
            />
            <input
              required
              value={newActive}
              onChange={(e) => setNewActive(e.target.value)}
              placeholder="Active Ingredient"
              className="rounded-xl bg-stone-800 border border-stone-700 px-3 py-2 text-white"
            />
            <input
              required
              value={newConc}
              onChange={(e) => setNewConc(e.target.value)}
              placeholder="Concentration (e.g. 25% w/w)"
              className="rounded-xl bg-stone-800 border border-stone-700 px-3 py-2 text-white"
            />
            <input
              required
              value={newManufacturer}
              onChange={(e) => setNewManufacturer(e.target.value)}
              placeholder="Manufacturer"
              className="rounded-xl bg-stone-800 border border-stone-700 px-3 py-2 text-white"
            />
            <input
              required
              value={newReg}
              onChange={(e) => setNewReg(e.target.value)}
              placeholder="CIR Registration Number"
              className="rounded-xl bg-stone-800 border border-stone-700 px-3 py-2 text-white"
            />
            <button
              type="submit"
              className="sm:col-span-2 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 font-bold text-white inline-flex items-center justify-center gap-1.5"
            >
              <PlusCircle className="w-4 h-4" />
              Add Verified Product
            </button>
          </form>
        </section>
      )}

      {/* Product Cards */}
      <div className="space-y-3">
        {shownProducts.map((p) => (
          <div
            key={p.id}
            className="bg-white rounded-3xl p-4 border border-stone-200 shadow-sm space-y-2.5"
          >
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="flex flex-wrap items-center gap-1.5">
                  <h2 className="font-bold text-base text-gray-900">{p.product_name}</h2>
                  {p.is_demo ? (
                    <span className="px-2 py-0.5 rounded bg-amber-100 text-amber-900 text-[10px] font-bold">
                      DEMO
                    </span>
                  ) : (
                    <span className="px-2 py-0.5 rounded bg-sky-100 text-sky-900 text-[10px] font-bold">
                      OFFICIAL CIB&amp;RC
                    </span>
                  )}
                  <span
                    className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                      p.record_status === "VERIFIED"
                        ? "bg-emerald-100 text-emerald-900"
                        : "bg-red-100 text-red-900"
                    }`}
                  >
                    {p.record_status}
                  </span>
                </div>
                <div className="text-xs text-stone-600 mt-0.5">
                  {p.formulation} • {p.active_ingredients.join(", ")} • {lang === "kn" ? "ವಿಷದ ಗುರುತು:" : "Band:"}{" "}
                  <strong>{p.toxicity_band}</strong>
                </div>
                <div className="text-[11px] text-stone-500 mt-0.5 flex flex-wrap items-center gap-1.5">
                  <span>{p.source.publisher} • {lang === "kn" ? "ಪರಿಶೀಲನೆ:" : "Verified:"} {p.verified_at}</span>
                  {p.source.document_url && (
                    <a
                      href={p.source.document_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-0.5 text-[#2E7CF6] hover:underline font-semibold"
                    >
                      PDF <ExternalLink className="w-3 h-3" />
                    </a>
                  )}
                </div>
              </div>
            </div>

            <div className="flex flex-wrap gap-1.5">
              {p.approved_uses.map((u) => (
                <span
                  key={u.id}
                  className={`px-2 py-1 rounded-lg text-[11px] font-medium border ${
                    u.is_prohibited
                      ? "bg-red-50 border-red-200 text-red-900"
                      : "bg-stone-50 border-stone-200 text-stone-800"
                  }`}
                >
                  {lang === "kn" ? `${u.crop_kn} (${u.pest_kn})` : `${u.crop} (${u.pest})`}
                  {u.is_prohibited ? " — PROHIBITED" : u.dosage_value ? ` — ${u.dosage_value} ${u.dosage_unit}` : ""}
                </span>
              ))}
            </div>

            <div className="flex flex-wrap gap-2 pt-1">
              <button
                onClick={() => selectForVerification(p)}
                className="flex-1 py-2.5 px-3 rounded-2xl bg-[#174D35] hover:bg-[#113b28] text-white text-xs sm:text-sm font-bold inline-flex items-center justify-center gap-1.5"
              >
                <CheckCircle2 className="w-4 h-4" />
                {lang === "kn" ? "ಈ ಔಷಧಿ ಪರಿಶೀಲಿಸಿ" : "Verify Crop Use"}
              </button>
              {showAdmin && (
                <button
                  onClick={() => toggleStatus(p)}
                  className="px-3 py-2.5 rounded-xl bg-stone-100 hover:bg-stone-200 text-xs font-bold text-stone-800"
                >
                  {p.record_status === "VERIFIED" ? "Mark Outdated" : "Mark Verified"}
                </button>
              )}
            </div>
          </div>
        ))}

        {filteredProducts.length > shownProducts.length && (
          <button
            type="button"
            onClick={() => setVisibleLimit((v) => v + 60)}
            className="w-full py-3 rounded-2xl bg-white border border-slate-200 text-xs font-extrabold text-[#174D35] hover:bg-slate-50 shadow-sm"
          >
            Show More ({filteredProducts.length - shownProducts.length} remaining)
          </button>
        )}
      </div>
    </div>
  );
}
