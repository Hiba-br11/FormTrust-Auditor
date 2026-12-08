import { Chip } from '@mui/material';

export default function ScoreBadge({ score }: { score: number }) {
  const color = score >= 80 ? 'error' : score >= 50 ? 'warning' : 'success';
  return <Chip label={score} color={color} size="small" sx={{ fontWeight: 600 }} />;
}