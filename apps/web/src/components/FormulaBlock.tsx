type Props = {
  name: string;
  equation: string;
  meaning?: string;
  variables?: string;
  meta?: string;
};

export default function FormulaBlock({ name, equation, meaning, variables, meta }: Props) {
  return (
    <div className="formula-block">
      <strong>{name}</strong>
      {meta && <span className="muted" style={{ fontSize: "0.75rem" }}>{meta}</span>}
      <div className="eq">{equation}</div>
      {meaning && <p className="meaning">{meaning}</p>}
      {variables && <p className="vars">{variables}</p>}
    </div>
  );
}
