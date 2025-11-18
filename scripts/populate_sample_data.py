"""
Script to populate ChromaDB with sample agricultural data
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from langchain_community.vectorstores import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_community.embeddings import HuggingFaceEmbeddings
from config.settings import settings


# Sample agricultural data to populate
SAMPLE_AGRICULTURAL_DATA = [
    # Government Schemes
    {
        "content": "PM-KISAN (Pradhan Mantri Kisan Samman Nidhi): Direct income support of ₹6,000 per year to farmer families. Paid in three equal instalments of ₹2,000 each every four months. All landholding farmer families eligible. No land size limit.",
        "metadata": {"category": "government_scheme", "source": "pmkisan.gov.in", "scheme_name": "PM-KISAN"}
    },
    {
        "content": "Kisan Credit Card (KCC): Provides adequate and timely credit support to farmers for their cultivation needs. Credit limit based on land holding and crops. Low interest rates (7% for prompt repayment). Insurance coverage included.",
        "metadata": {"category": "government_scheme", "source": "agricoop.gov.in", "scheme_name": "KCC"}
    },
    {
        "content": "Pradhan Mantri Fasal Bima Yojana (PMFBY): Crop insurance scheme providing financial support to farmers in case of crop loss due to natural calamities, pests, diseases. Very low premium: 2% for Kharif crops, 1.5% for Rabi crops.",
        "metadata": {"category": "government_scheme", "source": "pmfby.gov.in", "scheme_name": "PMFBY"}
    },
    
    # Crop Advisories
    {
        "content": "Rice cultivation: Best season Kharif (June-October). Requires 4-6 inches of standing water. Transplanting done 20-25 days after sowing. NPK requirement: 120:60:40 kg/ha. Harvest at 80-85% grain maturity.",
        "metadata": {"category": "crop_advisory", "crop": "rice", "season": "kharif"}
    },
    {
        "content": "Wheat cultivation: Best season Rabi (November-March). Requires well-drained soil, pH 6-7. Sowing depth 5-6 cm. NPK requirement: 120:60:40 kg/ha. Irrigation at CRI, tillering, jointing, flowering, and grain filling stages.",
        "metadata": {"category": "crop_advisory", "crop": "wheat", "season": "rabi"}
    },
    {
        "content": "Cotton cultivation: Sowing time: May-June. Requires warm climate, 50-100 cm rainfall. Plant spacing: 60-90 cm between rows. NPK requirement: 120:60:60 kg/ha. Watch for bollworm, whitefly pests. Hand picking starts at 120-130 days.",
        "metadata": {"category": "crop_advisory", "crop": "cotton", "season": "kharif"}
    },
    
    # Fertilizer Information
    {
        "content": "Urea: Contains 46% nitrogen. Promotes vegetative growth, green color. Apply in splits to reduce losses. Best for top-dressing. Mix with soil immediately after application. Do not apply on waterlogged soil.",
        "metadata": {"category": "fertilizer", "type": "nitrogen", "name": "urea"}
    },
    {
        "content": "DAP (Di-Ammonium Phosphate): Contains 18% N and 46% P2O5. Excellent for root development. Apply as basal dose before sowing. Suitable for all crops. Slightly acidic, good for alkaline soils.",
        "metadata": {"category": "fertilizer", "type": "phosphorus", "name": "dap"}
    },
    {
        "content": "MOP (Muriate of Potash): Contains 60% K2O. Improves disease resistance, grain quality. Apply as basal or with first irrigation. Essential for root crops, fruits. Avoid for tobacco, potato (use SOP instead).",
        "metadata": {"category": "fertilizer", "type": "potassium", "name": "mop"}
    },
    
    # Pest Control
    {
        "content": "Aphids: Small sap-sucking insects causing leaf curl, stunted growth. Organic control: Neem oil spray (3-5 ml/L), yellow sticky traps. Chemical: Imidacloprid 17.8% SL @ 0.3 ml/L. Natural predators: Ladybugs, lacewings.",
        "metadata": {"category": "pest_control", "pest_name": "aphids", "type": "insect"}
    },
    {
        "content": "Stem borer in rice: Larvae bore into stem causing dead heart, white ear. Organic: Trichogramma release @ 1 lakh/ha. Chemical: Cartap hydrochloride 4G @ 18 kg/ha. Prevention: Remove stubbles, avoid high nitrogen.",
        "metadata": {"category": "pest_control", "pest_name": "stem_borer", "crop": "rice"}
    },
    {
        "content": "Powdery mildew: Fungal disease causing white powdery coating on leaves. Organic: Sulfur dust @ 25 kg/ha, baking soda spray. Chemical: Sulfex @ 2g/L. Prevention: Proper spacing, drip irrigation, resistant varieties.",
        "metadata": {"category": "pest_control", "disease_name": "powdery_mildew", "type": "fungal"}
    },
    
    # Soil Health
    {
        "content": "Soil pH management: Ideal range 6.0-7.5 for most crops. Acidic soil (pH<6): Apply lime @ 2-5 ton/ha. Alkaline soil (pH>8): Apply gypsum @ 5-10 ton/ha, sulfur @ 500 kg/ha. Test soil every 2-3 years.",
        "metadata": {"category": "soil_health", "topic": "ph_management"}
    },
    {
        "content": "Organic matter importance: Improves soil structure, water retention, nutrient availability. Add FYM @ 10 ton/ha, vermicompost @ 5 ton/ha. Green manuring with dhaincha, sunhemp. Crop residue incorporation.",
        "metadata": {"category": "soil_health", "topic": "organic_matter"}
    },
    
    # Water Management
    {
        "content": "Drip irrigation: Most efficient, 90-95% water use efficiency. Suitable for row crops, orchards. Reduces weed growth, disease incidence. Initial cost high but saves water by 40-50%. Fertigation possible.",
        "metadata": {"category": "water_management", "irrigation_type": "drip"}
    },
    {
        "content": "Sprinkler irrigation: 70-80% efficient. Suitable for closely spaced crops, undulating terrain. Reduces labor cost. Can cause leaf wetness diseases. Not suitable during flowering for many crops.",
        "metadata": {"category": "water_management", "irrigation_type": "sprinkler"}
    },
]


def populate_vectordb():
    """Populate ChromaDB with sample agricultural data"""
    print("Initializing ChromaDB and embeddings...")
    
    # Initialize embeddings using HuggingFace (free and local)
    from langchain_community.embeddings import HuggingFaceEmbeddings
    embeddings = HuggingFaceEmbeddings(
        model_name="all-MiniLM-L6-v2"
    )
    
    # Create documents
    documents = [
        Document(page_content=item["content"], metadata=item["metadata"])
        for item in SAMPLE_AGRICULTURAL_DATA
    ]
    
    print(f"Created {len(documents)} documents")
    
    # Split documents
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        length_function=len,
    )
    
    split_docs = text_splitter.split_documents(documents)
    print(f"Split into {len(split_docs)} chunks")
    
    # Create/update vector store
    print("Creating vector store in ChromaDB...")
    vectorstore = Chroma.from_documents(
        documents=split_docs,
        embedding=embeddings,
        persist_directory=str(settings.chroma_persist_dir),
        collection_name="agricultural_knowledge"
    )
    
    print(f"✓ Successfully populated ChromaDB with {len(split_docs)} chunks!")
    print(f"✓ Persisted to: {settings.chroma_persist_dir}")
    
    # Test retrieval
    print("\nTesting retrieval...")
    results = vectorstore.similarity_search("What is PM-KISAN scheme?", k=2)
    print(f"Test query returned {len(results)} results:")
    for i, doc in enumerate(results, 1):
        print(f"\n{i}. {doc.page_content[:100]}...")
    
    print("\n✓ Vector database ready for use!")


if __name__ == "__main__":
    try:
        populate_vectordb()
    except Exception as e:
        print(f"✗ Error: {str(e)}")
        import traceback
        traceback.print_exc()
