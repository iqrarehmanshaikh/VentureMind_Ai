import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

export default function FinancialChart({ data }: { data: Array<Record<string, any>> }) {
  return <div className="report-block financial-chart">
    <div className="block-heading"><span className="block-icon finance">$</span><div><h3>Break-even units by pricing scenario</h3><small>ILLUSTRATIVE PYTHON CALCULATION</small></div></div>
    <ResponsiveContainer width="100%" height={190}>
      <BarChart data={data} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
        <CartesianGrid stroke="rgba(16,42,67,.12)" strokeDasharray="3 3" />
        <XAxis dataKey="name" tick={{ fontSize: 10, fill: '#102A43' }} axisLine={false} tickLine={false} />
        <YAxis tick={{ fontSize: 9, fill: '#102A43' }} axisLine={false} tickLine={false} />
        <Tooltip formatter={(value: number) => [`${value} units`, 'Break-even']} />
        <Bar dataKey="break_even_units" fill="#102A43" radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  </div>
}

