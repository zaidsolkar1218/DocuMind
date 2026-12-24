import { Sparkles } from "lucide-react";

type BrandProps = { compact?: boolean };

export function Brand({ compact = false }: BrandProps) {
  return <div className={compact ? "brand brand--compact" : "brand"}><span className="brand__mark"><Sparkles size={16} /></span><span className="brand__name">DocuMind<span>AI</span></span></div>;
}

