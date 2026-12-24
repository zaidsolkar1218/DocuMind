type SectionHeaderProps = { eyebrow?: string; title: string; description?: string; action?: React.ReactNode };

export function SectionHeader({ eyebrow, title, description, action }: SectionHeaderProps) {
  return <div className="section-header"><div>{eyebrow && <p className="eyebrow">{eyebrow}</p>}<h1>{title}</h1>{description && <p className="section-header__description">{description}</p>}</div>{action && <div className="section-header__action">{action}</div>}</div>;
}

