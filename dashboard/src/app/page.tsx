import { prisma } from '@/lib/prisma'

export const dynamic = 'force-dynamic'

// Add this interface to tell TS what the JSON looks like
interface MatchStats {
  home_score: number;
  away_score: number;
}

export default async function Home() {
  const tips = await prisma.tips.findMany({
    orderBy: { matches: { start_time: 'desc' } },
    include: {
      matches: {
        include: {
          home_team: true,
          away_team: true
          // The new fields (home_shots, etc) are auto-included because they are on the 'matches' model directly
        }
      }
    }
  })

  // --- 1. DATA PROCESSING ---
  let currentBankroll = 1000
  const betSize = 50

  // Storage for League Stats
  const leagueStats: Record<string, {
    bets: number,
    wins: number,
    profit: number,
    invested: number
  }> = {}

  const bankrollHistory = [...tips].reverse().map(tip => {
    const match = tip.matches
    const league = match!.league || 'Unknown'

    // Init League Stats if new
    if (!leagueStats[league]) {
      leagueStats[league] = { bets: 0, wins: 0, profit: 0, invested: 0 }
    }

    // Get Odds
    let odds = 0
    if (match?.odds && typeof match.odds === 'object') {
      const oddsObj = match.odds as Record<string, any>
      if (tip.market_type === '1X2') {
        odds = parseFloat(oddsObj[tip.selection!.toLowerCase()] || '0')
      } else if (tip.market_type === 'O/U2.5') {
        if (tip.selection === 'OVER') odds = parseFloat(oddsObj['over25'] || '0')
        if (tip.selection === 'UNDER') odds = parseFloat(oddsObj['under25'] || '0')
      }
    }

    // Calc Profit
    let profit = 0
    if (tip.result !== 'PENDING') {
      leagueStats[league].bets += 1
      leagueStats[league].invested += betSize

      if (tip.result === 'WON') {
        profit = (betSize * odds) - betSize
        leagueStats[league].wins += 1
      } else {
        profit = -betSize
      }
      leagueStats[league].profit += profit
    }

    currentBankroll += profit

    const stats = match?.full_time_stats as unknown as MatchStats

    return {
      ...tip,
      league,
      profit,
      odds,
      score: stats,
      bankrollSnapshot: currentBankroll
    }
  })

  const tableRows = [...bankrollHistory].reverse()
  const finalBankroll = currentBankroll
  const totalProfit = finalBankroll - 1000

  // Convert League Stats to Array & Sort by Profit
  const leaguesArray = Object.entries(leagueStats)
    .map(([name, stats]) => {
      const winRate = stats.bets > 0 ? (stats.wins / stats.bets) * 100 : 0
      const roi = stats.invested > 0 ? (stats.profit / stats.invested) * 100 : 0
      return { name, ...stats, winRate, roi }
    })
    .sort((a, b) => b.profit - a.profit) // Best leagues first

  return (
    <main className="min-h-screen bg-[#0f172a] text-slate-300 p-8 font-sans">
      <div className="max-w-7xl mx-auto space-y-8">

        {/* HEADER */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          <div className="md:col-span-2 p-6 bg-slate-800/50 rounded-2xl border border-slate-700">
            <h1 className="text-3xl font-bold text-white mb-2">
              Quant<span className="text-blue-500">Sports</span> Terminal
            </h1>
            <p className="text-slate-400 text-sm">
              Dynamic League Allocation • Trend Analysis
            </p>
          </div>
          <div className="p-6 bg-slate-800/50 rounded-2xl border border-slate-700">
            <div className="text-sm text-slate-400 mb-1">Total P/L</div>
            <div className={`text-3xl font-bold ${totalProfit >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
              ${totalProfit.toFixed(2)}
            </div>
          </div>
          <div className="p-6 bg-slate-800/50 rounded-2xl border border-slate-700">
            <div className="text-sm text-slate-400 mb-1">Active Markets</div>
            <div className="text-2xl font-bold text-white">{leaguesArray.length} Leagues</div>
          </div>
        </div>

        {/* --- THE LEAGUE MATRIX (New Feature) --- */}
        <div className="bg-slate-800/50 rounded-2xl border border-slate-700 overflow-hidden">
          <div className="p-6 border-b border-slate-700">
            <h2 className="text-lg font-semibold text-white">League Performance Matrix</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-900/50 text-xs uppercase font-medium text-slate-500">
                <tr>
                  <th className="px-6 py-4">League</th>
                  <th className="px-6 py-4 text-center">Status</th>
                  <th className="px-6 py-4 text-right">Bets</th>
                  <th className="px-6 py-4 text-right">Win Rate</th>
                  <th className="px-6 py-4 text-right">ROI</th>
                  <th className="px-6 py-4 text-right">Net Profit</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-700/50">
                {leaguesArray.map((league) => (
                  <tr key={league.name} className="hover:bg-slate-700/30">
                    <td className="px-6 py-4 font-bold text-white">{league.name}</td>
                    <td className="px-6 py-4 text-center">
                      {league.roi > 10 ? (
                        <span className="px-2 py-1 bg-emerald-500/10 text-emerald-400 rounded text-xs font-bold border border-emerald-500/20">🔥 HOT</span>
                      ) : league.roi > 0 ? (
                        <span className="px-2 py-1 bg-blue-500/10 text-blue-400 rounded text-xs font-bold border border-blue-500/20">STABLE</span>
                      ) : (
                        <span className="px-2 py-1 bg-rose-500/10 text-rose-400 rounded text-xs font-bold border border-rose-500/20">❄️ COLD</span>
                      )}
                    </td>
                    <td className="px-6 py-4 text-right font-mono">{league.bets}</td>
                    <td className="px-6 py-4 text-right font-mono text-slate-300">
                      {league.winRate.toFixed(1)}%
                    </td>
                    <td className={`px-6 py-4 text-right font-mono font-bold ${league.roi > 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                      {league.roi.toFixed(1)}%
                    </td>
                    <td className={`px-6 py-4 text-right font-mono font-bold ${league.profit > 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                      {league.profit > 0 ? '+' : ''}{league.profit.toFixed(2)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* BET HISTORY (Condensed) */}
        <div className="bg-slate-800/50 rounded-2xl border border-slate-700">
          <div className="p-6 border-b border-slate-700">
            <h2 className="text-lg font-semibold text-white">Recent Signals</h2>
          </div>
          <div className="overflow-x-auto max-h-96">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-900/50 text-xs uppercase font-medium text-slate-500 sticky top-0 backdrop-blur-md">
                <tr>
                  <th className="px-6 py-3">Date</th>
                  <th className="px-6 py-3">League</th>
                  <th className="px-6 py-3">Selection</th>
                  <th className="px-6 py-3 text-right">Result</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-700/50">
                {tableRows.slice(0, 50).map((row) => (
                  <tr key={row.id} className="hover:bg-slate-700/30">
                    <td className="px-6 py-3 font-mono text-slate-500">{new Date(row.matches?.start_time || '').toLocaleDateString()}</td>
                    <td className="px-6 py-3 text-slate-400">{row.league}</td>
                      <td className="px-6 py-4">
                        <div className="font-medium text-slate-200">
                          {row.matches!.home_team?.name} <span className="text-slate-500 text-xs">vs</span> {row.matches!.away_team?.name}
                        </div>

                        {/* NEW: MOMENTUM BAR (Only if match is finished) */}
                        {row.result !== 'PENDING' && (
                          <div className="mt-1.5 space-y-1">
                            <div className="text-xs text-slate-500 flex justify-between">
                              <span>ST: {row.matches!.home_shots || 0}</span>
                              <span>FT: {row.score?.home_score ?? 0} - {row.score?.away_score ?? 0}</span>
                              <span>ST: {row.matches!.away_shots || 0}</span>
                            </div>
                            {/* The Visual "Trend" Bar */}
                            <div className="flex h-1 w-full bg-slate-700 rounded-full overflow-hidden">
                              <div
                                style={{ width: `${(row.matches!.home_shots / ((row.matches!.home_shots + row.matches!.away_shots) || 1)) * 100}%` }}
                                className="bg-blue-500/50"
                              ></div>
                              <div
                                style={{ width: `${(row.matches!.away_shots / ((row.matches!.home_shots + row.matches!.away_shots) || 1)) * 100}%` }}
                                className="bg-purple-500/50"
                              ></div>
                            </div>
                          </div>
                        )}
                      </td>
                      <td className={`px-6 py-3 text-right font-bold ${row.profit > 0 ? 'text-emerald-400' : row.profit < 0 ? 'text-rose-400' : 'text-yellow-400'}`}>
                        {row.result}
                      </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

      </div>
    </main>
  )
}