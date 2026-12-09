# C:\Users\Dell\OneDrive\Documents\AI\utils\visualizer.py

import matplotlib.pyplot as plt
import plotly.graph_objects as go
import plotly.express as px
import seaborn as sns
import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional, Self
import matplotlib

# Set style
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")

class MarketVisualizer:
    """Utility class for creating visualizations - called by UI"""
    
    @staticmethod
    def plot_cluster_distribution(data: Dict[str, Any], figsize: tuple = (10, 6)):
        """Plot distribution of sequences across clusters"""
        fig, axes = plt.subplots(1, 2, figsize=figsize)
        
        # Plot 1: Cluster sizes
        ax = axes[0]
        n_clusters = data['optimal_clusters']
        cluster_sizes = []
        
        for i in range(n_clusters):
            size = np.sum(data['cluster_assignments'] == i)
            cluster_sizes.append(size)
        
        bars = ax.bar(range(n_clusters), cluster_sizes)
        ax.set_xlabel('Cluster')
        ax.set_ylabel('Number of Sequences')
        ax.set_title(f'Cluster Distribution (Total: {sum(cluster_sizes)})')
        
        # Add value labels
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height + 5,
                   f'{int(height)}', ha='center', va='bottom')
        
        # Plot 2: Confidence distribution
        ax = axes[1]
        confidence = data['confidence_scores']
        ax.hist(confidence, bins=30, alpha=0.7, color='steelblue', edgecolor='black')
        ax.set_xlabel('Confidence Score')
        ax.set_ylabel('Frequency')
        ax.set_title(f'Confidence Distribution\nMean: {confidence.mean():.3f}')
        ax.axvline(x=confidence.mean(), color='red', linestyle='--', alpha=0.7)
        
        plt.tight_layout()
        return fig
    
    @staticmethod
    def plot_latent_space(data: Dict[str, Any], interactive: bool = False):
        """Plot latent space with clusters"""
        Z_pca = data['latent_pca']
        clusters = data['cluster_assignments']
        
        if interactive:
            # Plotly interactive plot
            fig = px.scatter(
                x=Z_pca[:, 0], 
                y=Z_pca[:, 1],
                color=clusters.astype(str),
                title="Latent Space Visualization (PCA)",
                labels={'x': 'PC1', 'y': 'PC2', 'color': 'Cluster'},
                opacity=0.6
            )
            fig.update_traces(marker=dict(size=8))
            return fig
        else:
            # Matplotlib static plot
            fig, ax = plt.subplots(figsize=(8, 6))
            scatter = ax.scatter(Z_pca[:, 0], Z_pca[:, 1], 
                                c=clusters, cmap='tab10', 
                                s=20, alpha=0.7, edgecolors='k', linewidth=0.3)
            ax.set_xlabel('PC1')
            ax.set_ylabel('PC2')
            ax.set_title(f'Latent Space - {len(np.unique(clusters))} Clusters')
            plt.colorbar(scatter, ax=ax, label='Cluster')
            return fig
    
    @staticmethod
    def plot_sequence_analysis(sequence_data: Dict[str, Any], 
                              regime_data: Dict[str, Any],
                              technical_data: Optional[Dict[str, Any]] = None):
        """Create visualization for a single sequence analysis"""
        fig = plt.figure(figsize=(14, 8))
        
        # Create grid
        gs = fig.add_gridspec(2, 3)
        
        # Plot 1: Membership probabilities
        ax1 = fig.add_subplot(gs[0, 0])
        membership = np.array(sequence_data.get('membership_probs', []))
        if len(membership) > 0:
            bars = ax1.bar(range(len(membership)), membership)
            ax1.set_xlabel('Cluster')
            ax1.set_ylabel('Membership Probability')
            ax1.set_title(f'Cluster Membership\nPrimary: {sequence_data.get("cluster", -1)}')
            ax1.set_xticks(range(len(membership)))
            # Highlight primary cluster
            primary_cluster = sequence_data.get('cluster', -1)
            if 0 <= primary_cluster < len(bars):
                bars[primary_cluster].set_color('red')
        
        # Plot 2: Feature contributions
        ax2 = fig.add_subplot(gs[0, 1])
        features = sequence_data.get('feature_contributions', [])
        if features:
            feature_names = [f['feature'] for f in features[:5]]
            contributions = [f['contribution'] for f in features[:5]]
            bars = ax2.barh(range(len(feature_names)), contributions)
            ax2.set_yticks(range(len(feature_names)))
            ax2.set_yticklabels(feature_names)
            ax2.set_xlabel('Contribution to Cluster Assignment')
            ax2.set_title('Top Feature Contributions')
            # Color by sign of contribution
            for i, feat in enumerate(features[:5]):
                if feat.get('difference', 0) > 0:
                    bars[i].set_color('green')
                else:
                    bars[i].set_color('red')
        
        # Plot 3: Similar sequences
        ax3 = fig.add_subplot(gs[0, 2])
        similar_seqs = sequence_data.get('similar_sequences', [])
        if similar_seqs:
            distances = [s['distance'] for s in similar_seqs]
            clusters = [s['cluster'] for s in similar_seqs]
            scatter = ax3.scatter(distances, clusters, alpha=0.6)
            ax3.set_xlabel('Distance in Latent Space')
            ax3.set_ylabel('Cluster')
            ax3.set_title(f'Similar Sequences (n={len(similar_seqs)})')
        
        # Plot 4: Technical indicators if available
        if technical_data:
            ax4 = fig.add_subplot(gs[1, :])
            MarketVisualizer._plot_technical_indicators(ax4, technical_data)
        
        plt.tight_layout()
        return fig
    
    @staticmethod
    def _plot_technical_indicators(ax, technical_data: Dict[str, Any]):
        """Plot technical indicators"""
        signals = technical_data.get('technical_signals', {}).get('signals', [])
        if signals:
            signal_types = [s['indicator'] for s in signals]
            signal_strengths = []
            for s in signals:
                strength = s.get('strength', 'NEUTRAL')
                if strength == 'STRONG':
                    signal_strengths.append(3)
                elif strength == 'MEDIUM':
                    signal_strengths.append(2)
                elif strength == 'WEAK':
                    signal_strengths.append(1)
                else:
                    signal_strengths.append(0)
            
            colors = []
            for s in signals:
                signal = s.get('signal', '')
                if 'BUY' in signal or 'BULLISH' in signal:
                    colors.append('green')
                elif 'SELL' in signal or 'BEARISH' in signal:
                    colors.append('red')
                else:
                    colors.append('gray')
            
            y_pos = np.arange(len(signal_types))
            bars = ax.barh(y_pos, signal_strengths, color=colors, alpha=0.7)
            ax.set_yticks(y_pos)
            ax.set_yticklabels(signal_types)
            ax.set_xlabel('Signal Strength')
            ax.set_title('Technical Signals')
            ax.set_xlim(0, 4)
    
    @staticmethod
    def plot_regime_timeline(data: Dict[str, Any], ticker: str = None):
        """Plot regime transitions over time for a specific ticker"""
        if ticker:
            # Get sequences for this ticker
            from utils.data_loader import get_ticker_sequences
            ticker_df = get_ticker_sequences(data, ticker)
            
            if len(ticker_df) > 0:
                fig, ax = plt.subplots(figsize=(12, 4))
                
                # Convert dates if needed
                if 'start_date' in ticker_df.columns:
                    dates = pd.to_datetime(ticker_df['start_date'])
                    clusters = ticker_df['cluster'].values
                    
                    # Plot cluster transitions
                    ax.plot(dates, clusters, 'o-', alpha=0.7, linewidth=1)
                    ax.set_xlabel('Date')
                    ax.set_ylabel('Regime')
                    ax.set_title(f'Regime Transitions: {ticker}')
                    ax.grid(True, alpha=0.3)
                    
                    # Color by confidence
                    if 'confidence' in ticker_df.columns:
                        confidences = ticker_df['confidence'].values
                        scatter = ax.scatter(dates, clusters, c=confidences, 
                                            cmap='RdYlGn', s=50, alpha=0.7,
                                            edgecolors='black', linewidth=0.5)
                        plt.colorbar(scatter, ax=ax, label='Confidence')
                
                return fig
        
        return None
    
    @staticmethod
    def create_agent_dashboard(agent_results: List[Dict[str, Any]]):
        """Create visualization comparing multiple agent analyses"""
        if not agent_results:
            return None
        
        fig, axes = plt.subplots(1, len(agent_results), figsize=(5*len(agent_results), 4))
        if len(agent_results) == 1:
            axes = [axes]
        
        for i, (ax, result) in enumerate(zip(axes, agent_results)):
            agent_name = result.get('agent_name', f'Agent {i+1}')
            confidence = result.get('confidence', 0.5)
            
            # Create radar/spider plot for regime characteristics
            categories = ['Trend', 'Volatility', 'Momentum', 'Confidence', 'Volume']
            values = [0.7, 0.8, 0.6, confidence, 0.5]  # Example values
            
            angles = np.linspace(0, 2*np.pi, len(categories), endpoint=False).tolist()
            values += values[:1]  # Close the polygon
            angles += angles[:1]
            
            ax = fig.add_subplot(1, len(agent_results), i+1, polar=True)
            ax.plot(angles, values, 'o-', linewidth=2)
            ax.fill(angles, values, alpha=0.25)
            ax.set_xticks(angles[:-1])
            ax.set_xticklabels(categories)
            ax.set_ylim(0, 1)
            ax.set_title(f'{agent_name}\nConfidence: {confidence:.2f}')
        
        plt.tight_layout()
        return fig
    
    @staticmethod
    def plot_feature_correlations(data: Dict[str, Any]):
        """Plot correlation matrix of features"""
        if 'feature_matrix' not in data:
            return None
        
        # Calculate correlations
        feature_matrix = data['feature_matrix'].reshape(-1, data['feature_matrix'].shape[-1])
        corr_matrix = np.corrcoef(feature_matrix.T)
        
        fig, ax = plt.subplots(figsize=(10, 8))
        im = ax.imshow(corr_matrix, cmap='coolwarm', vmin=-1, vmax=1)
        
        # Add feature names
        feature_names = data.get('feature_names', [f'Feature {i}' for i in range(corr_matrix.shape[0])])
        ax.set_xticks(range(len(feature_names)))
        ax.set_yticks(range(len(feature_names)))
        ax.set_xticklabels(feature_names, rotation=45, ha='right')
        ax.set_yticklabels(feature_names)
        
        # Add correlation values
        for i in range(len(feature_names)):
            for j in range(len(feature_names)):
                text = ax.text(j, i, f'{corr_matrix[i, j]:.2f}',
                              ha="center", va="center", color="black", fontsize=8)
        
        ax.set_title('Feature Correlation Matrix')
        plt.colorbar(im, ax=ax)
        plt.tight_layout()
        
        return fig
    @staticmethod
    def plot_technical_validation(price_data, volatility, threshold=0.15, ticker=""):
        import matplotlib.pyplot as plt
        import numpy as np

        fig, axes = plt.subplots(2, 1, figsize=(12, 6), sharex=True)

        # Price plot
        axes[0].plot(price_data.index, price_data["Close"], linewidth=2)
        axes[0].set_title(f"{ticker} Price (Recent Data)")
        axes[0].set_ylabel("Price")
        axes[0].grid(True, alpha=0.3)

        # Volatility plot
        axes[1].plot(volatility.index, volatility, label="Rolling Volatility")
        axes[1].axhline(threshold, color="red", linestyle="--",
                        label=f"Regime Threshold ({threshold})")
        axes[1].set_title("Rolling Volatility")
        axes[1].set_ylabel("Volatility")
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)

        plt.tight_layout()
        return fig
