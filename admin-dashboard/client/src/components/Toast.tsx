import { CheckCircle2, Info, X } from "lucide-react";

export interface ToastItem {
  id: string;
  title: string;
  message?: string;
  tone?: "success" | "info";
}

export function ToastContainer({
  toasts,
  onDismiss,
}: {
  toasts: ToastItem[];
  onDismiss: (id: string) => void;
}) {
  if (toasts.length === 0) return null;
  return (
    <div className="fixed bottom-4 right-4 z-[70] flex flex-col gap-2 max-w-sm w-full pointer-events-none">
      {toasts.map((t) => (
        <div
          key={t.id}
          className="pointer-events-auto bg-white border border-slate-200 shadow-lg rounded-xl p-3.5 flex items-start gap-3 transition-all"
        >
          <div className={`mt-0.5 shrink-0 ${t.tone === "success" ? "text-emerald-600" : "text-[#15803D]"}`}>
            {t.tone === "success" ? <CheckCircle2 className="w-4 h-4" /> : <Info className="w-4 h-4" />}
          </div>
          <div className="flex-1 min-w-0">
            <div className="text-xs font-semibold text-[#0F172A]">{t.title}</div>
            {t.message && <div className="text-[11px] text-[#64748B] mt-0.5 line-clamp-2">{t.message}</div>}
          </div>
          <button
            onClick={() => onDismiss(t.id)}
            className="text-[#94A3B8] hover:text-[#0F172A] p-0.5 rounded"
            aria-label="Dismiss notification"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      ))}
    </div>
  );
}
