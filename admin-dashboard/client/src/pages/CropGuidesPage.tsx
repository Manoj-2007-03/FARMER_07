import { useEffect, useState } from "react";
import { CheckCircle2, Download, EyeOff, FileText, RefreshCw, Search, ShieldAlert } from "lucide-react";

const BOT_API = import.meta.env.VITE_BOT_API_BASE_URL || "http://127.0.0.1:8000";

interface GuideFile {
  filePath: string;
  fileSize: number;
  pages: number;
  downloadUrl: string;
}

interface CropGuideItem {
  cropId: string;
  name: { en: string; ta: string };
  scientificName: string;
  botanicalFamily: string;
  version: string;
  validationStatus: string;
  reviewStatus: string;
  published: boolean;
  lastReviewedAt?: string;
  referencesCount: number;
  guides: { en: GuideFile; ta: GuideFile };
}

interface DeliveryStats {
  byStatus: Record<string, number>;
  popularCrops: { crop_id: string; cnt: number }[];
  byLanguage: Record<string, number>;
}

export function CropGuidesPage() {
  const [items, setItems] = useState<CropGuideItem[]>([]);
  const [stats, setStats] = useState<DeliveryStats | null>(null);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadAll() {
    setLoading(true);
    setError("");
    try {
      const [gRes, sRes] = await Promise.all([
        fetch(`${BOT_API}/api/crop-guides`),
        fetch(`${BOT_API}/api/crop-guides/stats/deliveries`),
      ]);
      if (!gRes.ok) throw new Error(`Bot API returned ${gRes.status}`);
      const gData = await gRes.json();
      setItems(gData.items || []);
      if (sRes.ok) setStats(await sRes.json());
    } catch (e: any) {
      setError(e?.message || "Unable to reach SCCGS Bot API");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAll();
  }, []);

  async function togglePublish(crop: CropGuideItem) {
    const res = await fetch(`${BOT_API}/api/crop-guides/${crop.cropId}/status`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        published: !crop.published,
        review_status: !crop.published ? "approved" : crop.reviewStatus,
      }),
    });
    if (res.ok) loadAll();
  }

  const filtered = items.filter((it) => {
    const q = search.toLowerCase();
    return (
      !q ||
      it.name.en.toLowerCase().includes(q) ||
      it.name.ta.includes(q) ||
      it.scientificName.toLowerCase().includes(q) ||
      it.cropId.includes(q)
    );
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#1B4332]">Smart Crop Cultivation Guide System (SCCGS)</h1>
          <p className="text-xs text-[#64748B]">
            30 major Indian crops &bull; 60 pre-generated visual PDF handbooks (English &amp; Tamil)
          </p>
        </div>
        <button
          onClick={loadAll}
          className="inline-flex items-center gap-1.5 rounded-lg border border-[#CBD5E1] bg-white px-3 py-1.5 text-xs font-medium hover:bg-[#F8FAFC]"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Refresh
        </button>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-xl border border-[#E2E8F0] bg-white p-3.5">
          <div className="text-xs text-[#64748B]">Supported Crops</div>
          <div className="mt-1 text-2xl font-bold text-[#1B4332]">{items.length}</div>
        </div>
        <div className="rounded-xl border border-[#E2E8F0] bg-white p-3.5">
          <div className="text-xs text-[#64748B]">Pre-Generated PDFs</div>
          <div className="mt-1 text-2xl font-bold text-[#2D6A4F]">{items.length * 2}</div>
        </div>
        <div className="rounded-xl border border-[#E2E8F0] bg-white p-3.5">
          <div className="text-xs text-[#64748B]">Published Guides</div>
          <div className="mt-1 text-2xl font-bold text-[#16A34A]">{items.filter((i) => i.published).length}</div>
        </div>
        <div className="rounded-xl border border-[#E2E8F0] bg-white p-3.5">
          <div className="text-xs text-[#64748B]">WhatsApp Deliveries</div>
          <div className="mt-1 text-2xl font-bold text-[#0284C7]">{stats?.byStatus?.sent || 0}</div>
        </div>
      </div>

      <div className="flex items-center gap-2 rounded-lg border border-[#CBD5E1] bg-white px-3 py-2 max-w-md">
        <Search className="h-4 w-4 text-[#64748B]" />
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search English, Tamil, or scientific name..."
          className="w-full text-sm outline-none"
        />
      </div>

      {error && (
        <div className="rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900 flex items-center gap-2">
          <ShieldAlert className="h-4 w-4" /> {error} (Ensure FastAPI bot is running at {BOT_API})
        </div>
      )}

      <div className="overflow-x-auto rounded-xl border border-[#E2E8F0] bg-white">
        <table className="w-full text-left text-xs">
          <thead className="bg-[#F0FDF4] text-[#1B4332]">
            <tr>
              <th className="p-3 font-semibold">Crop (EN / TA)</th>
              <th className="p-3 font-semibold">Scientific Name</th>
              <th className="p-3 font-semibold">English PDF</th>
              <th className="p-3 font-semibold">Tamil PDF</th>
              <th className="p-3 font-semibold">Refs</th>
              <th className="p-3 font-semibold">Review Status</th>
              <th className="p-3 font-semibold">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F1F5F9]">
            {loading ? (
              <tr>
                <td colSpan={7} className="p-6 text-center text-[#64748B]">Loading crop guides...</td>
              </tr>
            ) : filtered.map((c) => (
              <tr key={c.cropId} className="hover:bg-[#F8FAFC]">
                <td className="p-3">
                  <div className="font-semibold text-[#0F172A]">{c.name.en}</div>
                  <div className="text-[#475569]">{c.name.ta}</div>
                </td>
                <td className="p-3 italic text-[#475569]">{c.scientificName}</td>
                <td className="p-3">
                  <a
                    href={`${BOT_API}${c.guides.en.downloadUrl}`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 rounded bg-[#ECFDF5] px-2 py-1 text-[#166534] hover:bg-[#D1FAE5]"
                  >
                    <Download className="h-3 w-3" /> EN ({c.guides.en.pages}p, {Math.round(c.guides.en.fileSize / 1024)}KB)
                  </a>
                </td>
                <td className="p-3">
                  <a
                    href={`${BOT_API}${c.guides.ta.downloadUrl}`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 rounded bg-[#EFF6FF] px-2 py-1 text-[#1E40AF] hover:bg-[#DBEAFE]"
                  >
                    <FileText className="h-3 w-3" /> TA ({c.guides.ta.pages}p, {Math.round(c.guides.ta.fileSize / 1024)}KB)
                  </a>
                </td>
                <td className="p-3 text-[#334155]">{c.referencesCount}</td>
                <td className="p-3">
                  <span
                    className={`inline-flex rounded-full px-2 py-0.5 font-medium ${
                      c.published ? "bg-green-100 text-green-800" : "bg-amber-100 text-amber-800"
                    }`}
                  >
                    {c.published ? "Published" : "Draft / Hidden"}
                  </span>
                  <div className="mt-0.5 text-[10px] text-[#64748B]">{c.reviewStatus}</div>
                </td>
                <td className="p-3">
                  <button
                    onClick={() => togglePublish(c)}
                    className="inline-flex items-center gap-1 rounded-md border border-[#CBD5E1] px-2 py-1 hover:bg-[#F1F5F9]"
                  >
                    {c.published ? (
                      <>
                        <EyeOff className="h-3 w-3" /> Unpublish
                      </>
                    ) : (
                      <>
                        <CheckCircle2 className="h-3 w-3 text-green-700" /> Approve &amp; Publish
                      </>
                    )}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
