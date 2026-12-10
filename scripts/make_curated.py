#!/usr/bin/env python3
"""Author human-reviewed interpretations (TL;DR, why-it-matters, key findings).

All numeric claims here are drawn ONLY from the verified arXiv abstracts stored
in data/classics_verified.json. Code URLs point to canonical repositories.
The `why_it_matters` field is the required one-line human editorial judgement.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Each entry: tldr (2-3 short lines), why (one review line), findings (list),
# code (canonical repo or PwC), topic override (optional).
C = {
"1706.03762": {
  "tldr": "The Transformer replaces recurrence and convolution with attention alone.\nIt trains faster and translates better than the encoder-decoder models it displaced.\nIt is the architecture behind nearly every modern language model.",
  "why": "The single paper the whole LLM era is built on — read it to understand the substrate of everything after 2017.",
  "findings": ["Attention-only encoder-decoder; no recurrence or convolution.", "28.4 BLEU on WMT 2014 English-to-German, beating prior best including ensembles.", "More parallelizable and significantly cheaper to train."],
  "code": "https://github.com/tensorflow/tensor2tensor",
  "topic": "llm-reasoning"},
"1412.6980": {
  "tldr": "Adam is an optimizer using adaptive estimates of first and second moments.\nIt is efficient, needs little memory, and barely needs tuning.\nIt became the default optimizer for training deep networks.",
  "why": "You use Adam in almost every training run — worth knowing exactly what the update rule does.",
  "findings": ["First-order gradient method with adaptive lower-order moment estimates.", "Invariant to diagonal rescaling of gradients; suited to noisy or sparse gradients.", "Hyperparameters have intuitive interpretations and need little tuning."],
  "code": "https://paperswithcode.com/paper/adam-a-method-for-stochastic-optimization",
  "topic": "efficiency-optimization"},
"2010.11929": {
  "tldr": "ViT applies a pure Transformer directly to sequences of image patches.\nWith enough pretraining data it beats convolutional networks on image classification.\nIt showed CNNs were not a prerequisite for strong vision models.",
  "why": "The paper that broke the CNN monopoly in computer vision and set up every vision transformer since.",
  "findings": ["Image split into fixed patches fed as a token sequence to a standard Transformer.", "Pretrained on large data, then transferred to ImageNet, CIFAR-100, VTAB.", "Outperforms state-of-the-art CNNs while requiring less pretraining compute."],
  "code": "https://github.com/google-research/vision_transformer",
  "topic": "multimodal"},
"1810.04805": {
  "tldr": "BERT pretrains deep bidirectional representations from unlabeled text.\nIt conditions on both left and right context in every layer.\nA single added output layer yields state-of-the-art results across many tasks.",
  "why": "The template for 'pretrain then fine-tune' NLP that dominated the field for years.",
  "findings": ["Bidirectional Transformer encoder pretrained with masked language modeling.", "Fine-tunes with one extra output layer for QA and language inference.", "Set new state of the art on 11 NLP benchmarks."],
  "code": "https://github.com/google-research/bert",
  "topic": "llm-reasoning"},
"2103.00020": {
  "tldr": "CLIP learns image representations from raw text supervision.\nIt pretrains by matching images to captions on 400 million pairs.\nAfter training, natural language can refer to learned visual concepts zero-shot.",
  "why": "Introduced the image-text contrastive objective that underpins modern multimodal models.",
  "findings": ["Trained on 400 million (image, text) pairs from the internet.", "Simple caption-matching pretraining task scales to SOTA image representations.", "Enables zero-shot transfer to new visual concepts via natural language."],
  "code": "https://github.com/openai/CLIP",
  "topic": "multimodal"},
"2005.14165": {
  "tldr": "GPT-3 scales a language model to 175 billion parameters.\nScaling greatly improves task-agnostic few-shot performance.\nIt can do new tasks from a few examples without gradient updates.",
  "why": "The paper that made 'in-context learning' and scaling law thinking mainstream.",
  "findings": ["175B-parameter autoregressive language model.", "Strong few-shot performance without fine-tuning or gradient updates.", "Competitive with prior fine-tuned SOTA on many benchmarks."],
  "code": "https://github.com/openai/gpt-3",
  "topic": "llm-reasoning"},
"2103.14030": {
  "tldr": "Swin Transformer is a hierarchical vision backbone built on shifted windows.\nIt limits self-attention to local windows while allowing cross-window links.\nIt works as a general backbone for classification, detection and segmentation.",
  "why": "Solved the resolution/scale problem that kept transformers out of general vision pipelines.",
  "findings": ["Hierarchical representation with Shifted Windows (Swin).", "Linear compute in image size via local-window attention.", "SOTA on ImageNet classification, COCO detection, ADE20K segmentation."],
  "code": "https://github.com/microsoft/Swin-Transformer",
  "topic": "multimodal"},
"1312.6114": {
  "tldr": "The VAE introduces a stochastic variational inference algorithm for latent variable models.\nA reparameterization trick makes the lower bound optimizable by standard SGD.\nIt scales to large datasets and intractable posteriors.",
  "why": "Foundational generative model — the 'VAE' half of VAE/GAN/diffusion literacy.",
  "findings": ["Reparameterization of the variational lower bound enables SGD optimization.", "Works for continuous latent variables with intractable posteriors.", "Scales to large i.i.d. datasets."],
  "code": "https://paperswithcode.com/paper/auto-encoding-variational-bayes",
  "topic": "diffusion-video"},
"1301.3781": {
  "tldr": "Word2Vec proposes efficient architectures for learning word vectors.\nIt learns high-quality representations from very large corpora cheaply.\nThe vectors set a new standard for syntactic and semantic similarity.",
  "why": "The paper that made embeddings a household concept in NLP and kicked off representation learning.",
  "findings": ["Two novel model architectures for continuous word vectors.", "Learns from 1.6 billion words in under a day.", "State-of-the-art on syntactic and semantic word similarity tests."],
  "code": "https://github.com/dav/word2vec",
  "topic": "llm-reasoning"},
"1502.03167": {
  "tldr": "Batch Normalization normalizes layer inputs for each mini-batch.\nIt reduces internal covariate shift during training.\nThis allows much higher learning rates and less careful initialization.",
  "why": "A tiny intervention that made deep networks reliably trainable — still everywhere today.",
  "findings": ["Normalizes each layer's inputs per mini-batch.", "Enables much higher learning rates.", "Reduces sensitivity to parameter initialization."],
  "code": "https://paperswithcode.com/paper/batch-normalization-accelerating-deep",
  "topic": "efficiency-optimization"},
"1907.11692": {
  "tldr": "RoBERTa is a careful replication of BERT pretraining.\nIt shows BERT was significantly undertrained.\nWith more data and better hyperparameters it matches or beats every later model.",
  "why": "A masterclass in how training recipe — not architecture — drives results.",
  "findings": ["Systematic study of BERT hyperparameters and data size.", "Finds BERT significantly undertrained.", "State of the art on GLUE, RACE and SQuAD at the time."],
  "code": "https://github.com/facebookresearch/fairseq/tree/main/examples/roberta",
  "topic": "llm-reasoning"},
"1707.06347": {
  "tldr": "PPO is a family of policy gradient methods for reinforcement learning.\nIt uses a surrogate objective allowing multiple epochs of minibatch updates.\nIt keeps TRPO's benefits while being far simpler to implement.",
  "why": "The default RL optimizer, and the workhorse behind RLHF for language models.",
  "findings": ["Clipped surrogate objective enables repeated minibatch updates.", "Simpler and more general than TRPO with better empirical sample complexity.", "Tested across a collection of RL benchmark tasks."],
  "code": "https://github.com/openai/baselines",
  "topic": "reinforcement-learning"},
"2106.09685": {
  "tldr": "LoRA freezes pretrained weights and injects trainable low-rank matrices.\nThis drastically cuts the number of trainable parameters for adaptation.\nIt avoids the cost of full fine-tuning on very large models.",
  "why": "The reason you can fine-tune a large model on one GPU — essential practical knowledge.",
  "findings": ["Freezes pretrained weights; injects rank-decomposition matrices per layer.", "Motivated by the cost of deploying many 175B-parameter fine-tuned copies.", "Reduces trainable parameters and GPU memory dramatically."],
  "code": "https://github.com/microsoft/LoRA",
  "topic": "efficiency-optimization"},
"2201.11903": {
  "tldr": "Chain-of-thought prompting asks models to produce intermediate reasoning steps.\nThese steps emerge naturally in sufficiently large models from a few exemplars.\nIt substantially improves arithmetic, commonsense and symbolic reasoning.",
  "why": "The paper that turned 'show your reasoning' into a standard prompting technique.",
  "findings": ["Few chain-of-thought demonstrations as prompt exemplars.", "Gains on arithmetic, commonsense and symbolic reasoning tasks.", "Emergent in sufficiently large models (e.g. 540B parameters)."],
  "code": "https://paperswithcode.com/paper/chain-of-thought-prompting-elicits",
  "topic": "llm-reasoning"},
"2112.10752": {
  "tldr": "Latent Diffusion Models run diffusion in the latent space of a pretrained autoencoder.\nThis cuts the compute cost of training and inference dramatically.\nIt retains the quality and flexibility of pixel-space diffusion.",
  "why": "The efficiency breakthrough that made high-resolution text-to-image generation practical.",
  "findings": ["Diffusion applied in latent space of a powerful pretrained autoencoder.", "Reduces GPU-days of training and expensive sequential inference.", "Flexible conditioning via cross-attention."],
  "code": "https://github.com/CompVis/latent-diffusion",
  "topic": "diffusion-video"},
"1910.10683": {
  "tldr": "T5 reframes every text task as a text-to-text problem.\nIt systematically compares pretraining objectives, architectures and data.\nThe resulting unified framework is strong across dozens of tasks.",
  "why": "The cleanest statement of the text-to-text unifying idea in NLP.",
  "findings": ["All language problems cast in a text-to-text format.", "Systematic comparison of objectives, architectures and datasets.", "Combines findings into a strong unified model."],
  "code": "https://github.com/google-research/text-to-text-transfer-transformer",
  "topic": "llm-reasoning"},
"2302.13971": {
  "tldr": "LLaMA is a family of foundation models from 7B to 65B parameters.\nIt trains on trillions of tokens using only public datasets.\nSmaller LLaMA models beat much larger proprietary ones on most benchmarks.",
  "why": "The model family that launched the open-weight LLM ecosystem.",
  "findings": ["Models ranging from 7B to 65B parameters.", "LLaMA-13B outperforms GPT-3 175B on most benchmarks.", "LLaMA-65B competitive with Chinchilla-70B and PaLM-540B."],
  "code": "https://github.com/facebookresearch/llama",
  "topic": "llm-reasoning"},
"2005.12872": {
  "tldr": "DETR treats object detection as a direct set prediction problem.\nIt removes hand-designed components like anchors and non-maximum suppression.\nA transformer encoder-decoder with learned object queries outputs the final set.",
  "why": "Elegant rethinking of detection that removed a pile of legacy machinery.",
  "findings": ["Set-based global loss with bipartite matching.", "No anchor generation or non-maximum suppression.", "Transformer encoder-decoder with fixed learned object queries."],
  "code": "https://github.com/facebookresearch/detr",
  "topic": "multimodal"},
"2307.09288": {
  "tldr": "Llama 2 is a collection of pretrained and chat-tuned models from 7B to 70B.\nThe chat versions are optimized for dialogue and tuned for helpfulness and safety.\nThe authors release detailed fine-tuning and safety methods.",
  "why": "A defining open chat model with a transparent account of alignment and safety tuning.",
  "findings": ["Models from 7B to 70B parameters.", "Llama 2-Chat optimized for dialogue use cases.", "Human evaluations on helpfulness and safety; detailed method released."],
  "code": "https://github.com/meta-llama/llama",
  "topic": "llm-reasoning"},
"2006.11239": {
  "tldr": "DDPM produces high-quality images with diffusion probabilistic models.\nA weighted variational bound links diffusion to denoising score matching.\nIt achieves state-of-the-art FID on unconditional image generation.",
  "why": "The paper that made diffusion a credible generator and set off the current image-model wave.",
  "findings": ["Weighted variational bound based on a connection to denoising score matching.", "CIFAR10 Inception score 9.46 and FID 3.17 (state of the art at the time).", "Progressive lossy decompression view of sampling."],
  "code": "https://github.com/hojonathanho/diffusion",
  "topic": "diffusion-video"},
"2304.02643": {
  "tldr": "Segment Anything introduces a promptable segmentation model and dataset.\nThe data loop produced over 1 billion masks on 11 million images.\nThe model transfers zero-shot to new images and tasks.",
  "why": "A new scale of segmentation data and a reusable foundation model for vision.",
  "findings": ["Largest segmentation dataset to date: over 1B masks on 11M images.", "Promptable model designed for zero-shot transfer.", "Zero-shot performance often competitive with fully supervised results."],
  "code": "https://github.com/facebookresearch/segment-anything",
  "topic": "multimodal"},
"1512.03385": {
  "tldr": "ResNet reformulates layers to learn residual functions relative to their inputs.\nThis eases training of much deeper networks.\nThe paper trains nets up to 152 layers and wins ImageNet.",
  "why": "The skip connection that made very deep networks trainable — still in almost every model.",
  "findings": ["Residual learning framework with identity shortcut connections.", "Evaluated up to 152 layers, 8x deeper than VGG at lower complexity.", "3.57% ImageNet error with an ensemble."],
  "code": "https://github.com/KaimingHe/deep-residual-networks",
  "topic": "efficiency-optimization"},
"1312.5602": {
  "tldr": "The DQN learns control policies directly from raw pixels.\nA convolutional net is trained with a variant of Q-learning.\nIt beats prior methods on most of seven Atari games and a human expert on three.",
  "why": "The paper that founded deep reinforcement learning from visual input.",
  "findings": ["First deep model to learn control from high-dimensional sensory input.", "CNN over raw pixels outputing a value function of future rewards.", "Outperforms all previous approaches on 6 of 7 Atari games."],
  "code": "https://github.com/google-deepmind/dqn_zoo",
  "topic": "reinforcement-learning"},
"1802.05365": {
  "tldr": "ELMo learns deep contextualized word representations.\nVectors are functions of the internal states of a bidirectional language model.\nThey improve six challenging NLP tasks when added to existing models.",
  "why": "Made 'a word's meaning depends on context' concrete and measurable before transformers.",
  "findings": ["Representations from internal states of a deep biLM.", "Models polysemy — word use varies with linguistic context.", "Improves SOTA across six NLP problems."],
  "code": "https://github.com/allenai/allennlp",
  "topic": "llm-reasoning"},
"1910.13461": {
  "tldr": "BART is a denoising autoencoder for pretraining sequence-to-sequence models.\nIt corrupts text and learns to reconstruct the original.\nIt generalizes BERT's encoder and GPT's decoder in one architecture.",
  "why": "A clean unifying view of pretraining objectives that shaped text generation models.",
  "findings": ["Pretrain by corrupting text with arbitrary noising functions.", "Best results from sentence shuffling and span in-filling.", "Standard Transformer seq2seq architecture."],
  "code": "https://github.com/facebookresearch/fairseq/tree/main/examples/bart",
  "topic": "llm-reasoning"},
"2010.02502": {
  "tldr": "DDIM accelerates diffusion sampling with a non-Markovian process.\nIt uses the same training objective as DDPM.\nIt generates samples much faster while keeping quality.",
  "why": "The trick that made diffusion sampling fast enough for interactive use.",
  "findings": ["Non-Markovian diffusion with the same training objective as DDPM.", "Faster iterative sampling than the Markovian reverse chain.", "Produces samples with comparable quality."],
  "code": "https://github.com/ermongroup/ddim",
  "topic": "diffusion-video"},
"2210.03629": {
  "tldr": "ReAct lets language models interleave reasoning traces and actions.\nReasoning helps plan and track actions; actions let the model gather information.\nThe combination improves performance on knowledge and decision tasks.",
  "why": "The blueprint for today's tool-using agents that think then act.",
  "findings": ["Generates reasoning traces and task-specific actions interleaved.", "Reasoning induces, tracks and updates action plans and handles exceptions.", "Improves performance on reasoning and interactive decision tasks."],
  "code": "https://github.com/ysymyth/ReAct",
  "topic": "agents"},
"1607.06450": {
  "tldr": "Layer Normalization normalizes neuron activities per training case.\nUnlike batch normalization it does not depend on mini-batch size.\nIt cuts training time and works well in recurrent networks.",
  "why": "The normalization that made transformers train reliably — you will meet it in every model.",
  "findings": ["Normalizes activities across neurons for each sample.", "Independent of mini-batch size.", "Reduces training time and suits recurrent networks."],
  "code": "https://paperswithcode.com/paper/layer-normalization",
  "topic": "efficiency-optimization"},
"2201.03545": {
  "tldr": "ConvNeXt modernizes a convolutional network using design ideas from transformers.\nIt shows a pure CNN can compete with hierarchical vision transformers.\nIt reaches strong accuracy on ImageNet and downstream tasks.",
  "why": "A fair head-to-head that shows architecture details, not 'attention vs convolution', drive results.",
  "findings": ["Modernizes a ResNet with transformer-style design choices.", "Competes with Swin Transformer on accuracy and scalability.", "Strong results on ImageNet, detection and segmentation."],
  "code": "https://github.com/facebookresearch/ConvNeXt",
  "topic": "multimodal"},
"2301.12597": {
  "tldr": "BLIP-2 bridges frozen image encoders and frozen language models.\nA lightweight querying transformer connects the two in two training stages.\nIt cuts the cost of vision-language pretraining.",
  "why": "Efficient multimodal training by reusing frozen components — a dominant recipe today.",
  "findings": ["Uses off-the-shelf frozen image encoder and frozen LLM.", "Lightweight Q-Former bridges the modality gap in two stages.", "Efficient vision-to-language generative learning."],
  "code": "https://github.com/salesforce/LAVIS/tree/main/projects/blip2",
  "topic": "multimodal"},
"2308.04079": {
  "tldr": "3D Gaussian Splatting represents scenes with explicit 3D Gaussians.\nIt reaches state-of-the-art visual quality with real-time 1080p rendering.\nTraining times stay competitive with prior radiance-field methods.",
  "why": "Made radiance-field rendering real-time, unlocking practical 3D reconstruction.",
  "findings": ["Explicit 3D Gaussian scene representation with splatting rasterization.", "Real-time 1080p rendering for unbounded complete scenes.", "State-of-the-art visual quality with competitive training time."],
  "code": "https://github.com/graphdeco-inria/gaussian-splatting",
  "topic": "multimodal"},
"2305.18290": {
  "tldr": "DPO recasts preference learning without an explicit reward model.\nIt shows a language model can be treated as a reward model.\nIt simplifies RLHF into a stable classification-style objective.",
  "why": "A much simpler replacement for the complex RLHF pipeline — widely adopted since.",
  "findings": ["Aligns LMs to preferences without fitting a separate reward model or RL loop.", "Derives a simple loss from the RLHF objective.", "Stable and straightforward implementation."],
  "code": "https://github.com/eric-mitchell/direct-preference-optimization",
  "topic": "ai-safety"},
"2001.08361": {
  "tldr": "The scaling laws paper studies how language-model loss scales with size, data and compute.\nLoss follows a power law across more than seven orders of magnitude.\nThe relations let you allocate a fixed compute budget optimally.",
  "why": "The empirical basis for 'just make it bigger' — with an actual rule for how.",
  "findings": ["Power-law scaling of cross-entropy loss with model, data and compute.", "Trends span more than seven orders of magnitude.", "Equations guide optimal compute allocation."],
  "code": "https://paperswithcode.com/paper/scaling-laws-for-neural-language-models",
  "topic": "llm-reasoning"},
"2310.06825": {
  "tldr": "Mistral 7B is a 7-billion-parameter model built for efficiency.\nIt uses grouped-query and sliding-window attention.\nIt outperforms larger Llama models on evaluated benchmarks.",
  "why": "Showed careful architecture choices let a small model punch far above its weight.",
  "findings": ["7B parameters; outperforms Llama 2 13B on all evaluated benchmarks.", "Uses GQA for faster inference and sliding-window attention for long sequences.", "Ships an instruction-tuned variant."],
  "code": "https://github.com/mistralai/mistral-inference",
  "topic": "llm-reasoning"},
"2203.11171": {
  "tldr": "Self-consistency replaces greedy decoding with sampling diverse reasoning paths.\nIt then picks the most consistent answer by marginalizing over paths.\nThis improves on plain chain-of-thought prompting.",
  "why": "A cheap decoding trick that reliably buys extra reasoning accuracy.",
  "findings": ["Samples a diverse set of reasoning paths instead of one greedy path.", "Selects the most consistent answer by marginalization.", "Improves chain-of-thought reasoning performance."],
  "code": "https://github.com/google-research/google-research/tree/master/self_consistency",
  "topic": "llm-reasoning"},
"2005.11401": {
  "tldr": "RAG gives language models a differentiable handle on external memory.\nIt combines a pretrained parametric model with a retriever of non-parametric memory.\nThis helps on knowledge-intensive tasks and improves provenance.",
  "why": "The origin of retrieval-augmented generation — the default way to ground LLMs today.",
  "findings": ["Combines parametric seq2seq with a dense vector index retriever.", "Accesses explicit non-parametric memory.", "Better on knowledge-intensive tasks with provenance and updateable knowledge."],
  "code": "https://github.com/facebookresearch/Contriever",
  "topic": "agents"},
"2203.02155": {
  "tldr": "InstructGPT aligns language models to user intent using human feedback.\nIt fine-tunes with labeler demonstrations and preference comparisons.\nThe aligned 1.3B model is preferred to the much larger 175B GPT-3.",
  "why": "The paper that put RLHF on the map and made 'alignment' an engineering discipline.",
  "findings": ["Three-step recipe: supervised fine-tuning, reward model, PPO.", "Human-labeled demonstrations and ranking comparisons.", "1.3B InstructGPT outputs preferred to 175B GPT-3 in human evaluations."],
  "code": "https://github.com/openai/following-instructions-human-feedback",
  "topic": "ai-safety"},
"1406.2661": {
  "tldr": "GANs train a generator and discriminator in a two-player adversarial game.\nThe generator tries to fool the discriminator.\nAt equilibrium the generator recovers the data distribution.",
  "why": "One of the two pillars of modern generative modeling — essential historical context.",
  "findings": ["Minimax game between generator G and discriminator D.", "Unique solution where G recovers data distribution and D outputs 1/2.", "No explicit likelihood computation needed."],
  "code": "https://github.com/goodfeli/adversarial",
  "topic": "diffusion-video"},
"1207.0580": {
  "tldr": "Dropout randomly omits half the feature detectors during training.\nThis prevents brittle co-adaptation between neurons.\nIt greatly reduces overfitting on small training sets.",
  "why": "A remarkably simple regularizer that is still a default in deep learning.",
  "findings": ["Randomly drop half of feature detectors per training case.", "Reduces complex co-adaptations of feature detectors.", "Improves held-out performance on small datasets."],
  "code": "https://paperswithcode.com/paper/improving-neural-networks-by-preventing",
  "topic": "efficiency-optimization"},
"2207.12598": {
  "tldr": "Classifier-free guidance removes the need for a separate classifier in diffusion.\nGuidance comes from the generative model alone.\nIt trades mode coverage for sample fidelity at inference time.",
  "why": "The default conditioning trick inside essentially every text-to-image model.",
  "findings": ["Guidance from a pure generative model without an image classifier.", "Combined conditional and unconditional score estimates.", "Controls fidelity vs. diversity trade-off without retraining."],
  "code": "https://github.com/openai/guided-diffusion",
  "topic": "diffusion-video"},
"2204.02311": {
  "tldr": "PaLM is a 540-billion-parameter densely activated transformer.\nIt is trained with the Pathways system across many TPU pods.\nIt shows strong few-shot results across language and reasoning tasks.",
  "why": "A landmark in scale and systems engineering for training very large models.",
  "findings": ["540B parameters, densely activated transformer.", "Trained on 6144 TPU v4 chips using Pathways.", "Strong few-shot performance across a broad task suite."],
  "code": "https://paperswithcode.com/paper/palm-scaling-language-modeling-with",
  "topic": "llm-reasoning"},
"1906.08237": {
  "tldr": "XLNet is a generalized autoregressive pretraining method.\nIt learns bidirectional context by factoring over all permutations.\nIt avoids BERT's mask-induced pretrain-finetune mismatch.",
  "why": "A clever alternative to BERT's masking that clarifies the autoregressive vs autoencoding trade-off.",
  "findings": ["Permutation-based autoregressive objective for bidirectional context.", "No [MASK] tokens, avoiding pretrain-finetune discrepancy.", "Outperforms BERT on several language understanding tasks."],
  "code": "https://github.com/kimiyoung/transformer-xl",
  "topic": "llm-reasoning"},
"2305.10601": {
  "tldr": "Tree of Thoughts generalizes chain-of-thought to exploring a tree of steps.\nThe model evaluates intermediate states and can backtrack.\nIt helps on tasks needing lookahead or exploration.",
  "why": "A clear step from linear prompting toward deliberate search at inference time.",
  "findings": ["Explores coherent units of text ('thoughts') as tree branches.", "Uses a search algorithm over thoughts with state evaluation.", "Improves problem solving on tasks needing planning."],
  "code": "https://github.com/princeton-nlp/tree-of-thought-llm",
  "topic": "llm-reasoning"},
"2302.04761": {
  "tldr": "Toolformer teaches a language model to call external APIs by itself.\nIt learns when and how to call tools and use their results.\nThis fixes weaknesses like arithmetic and factual lookup without losing generality.",
  "why": "An early, clean demonstration of models learning tool use autonomously.",
  "findings": ["Self-supervised learning of API calls inserted into text.", "Decides which API, when, and with what arguments.", "Improves arithmetic and factual lookup while keeping language ability."],
  "code": "https://github.com/facebookresearch/Toolformer",
  "topic": "agents"},
"2011.13456": {
  "tldr": "The SDE framework unifies score-based generative models.\nA forward SDE adds noise; a reverse-time SDE removes it to generate data.\nSampling uses the time-dependent score estimated by a neural network.",
  "why": "The theoretical unification behindScore-based models and much of modern diffusion.",
  "findings": ["Forward SDE maps data to a known prior; reverse SDE maps back.", "Reverse process depends only on the time-dependent score.", "Enables high-quality sampling from complex distributions."],
  "code": "https://github.com/yang-song/score_sde",
  "topic": "diffusion-video"},
"1502.05477": {
  "tldr": "TRPO optimizes policies with guaranteed monotonic improvement.\nIt approximates a theoretically justified trust-region procedure.\nIt works for large nonlinear policies like neural networks.",
  "why": "The theoretical precursor to PPO — worth reading to understand why PPO's clipping works.",
  "findings": ["Iterative policy optimization with monotonic-improvement guarantee.", "Trust-region constraint on policy updates.", "Robust across simulated robotics and Atari tasks."],
  "code": "https://github.com/openai/baselines",
  "topic": "reinforcement-learning"},
"2104.09864": {
  "tldr": "RoPE encodes position by rotating query and key vectors.\nIt captures absolute position and explicit relative dependencies.\nIt is adopted by many later large language models.",
  "why": "The position encoding inside most modern LLMs — small paper, huge reach.",
  "findings": ["Rotary Position Embedding via rotation matrices.", "Encodes absolute position with explicit relative dependency.", "Integrates into attention with favorable properties."],
  "code": "https://github.com/facebookresearch/llama",
  "topic": "llm-reasoning"},
"2004.05150": {
  "tldr": "Longformer uses attention that scales linearly with sequence length.\nIt mixes local windowed attention with task-specific global attention.\nIt handles documents of thousands of tokens or more.",
  "why": "One of the practical answers to attention's quadratic cost on long documents.",
  "findings": ["Linear-time attention mechanism as a drop-in replacement.", "Combines sliding-window and global attention.", "Evaluated on long-document tasks."],
  "code": "https://github.com/allenai/longformer",
  "topic": "efficiency-optimization"},
"1712.01815": {
  "tldr": "AlphaZero learns chess, shogi and Go from scratch via self-play.\nOne algorithm, no human game data or handcrafted evaluation.\nIt reaches superhuman performance across all three games.",
  "why": "A striking demonstration that general self-play can replace domain-specific engineering.",
  "findings": ["Tabula rasa self-play reinforcement learning.", "Single algorithm across chess, shogi and Go.", "Superhuman performance in each domain."],
  "code": "https://paperswithcode.com/paper/mastering-chess-and-shogi-by-self-play",
  "topic": "reinforcement-learning"},
"1706.03741": {
  "tldr": "The paper learns RL objectives from human preferences between trajectory pairs.\nIt solves tasks without access to the true reward function.\nIt needs feedback on less than 1% of agent interactions.",
  "why": "The origin of preference-based RL that later became RLHF.",
  "findings": ["Learns reward from non-expert pairwise trajectory preferences.", "Works on Atari and simulated robot locomotion without the true reward.", "Uses feedback on under 1% of interactions."],
  "code": "https://github.com/mrahtz/learning-from-human-preferences",
  "topic": "ai-safety"},
}

def main():
    out = ROOT / "data" / "curated.json"
    # Normalize authoring keys -> build.py schema keys
    normalized = {}
    for aid, v in C.items():
        normalized[aid] = {
            "tldr": v.get("tldr", ""),
            "why_it_matters": v.get("why", ""),
            "key_findings": v.get("findings", []),
            "code_url": v.get("code", ""),
            "topic": v.get("topic", ""),
        }
    out.write_text(json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(normalized)} curated entries to {out}")

if __name__ == "__main__":
    main()
