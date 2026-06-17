document.addEventListener('DOMContentLoaded', () => {
    // Views
    const uploadView = document.getElementById('uploadView');
    const progressView = document.getElementById('progressView');
    const resultsView = document.getElementById('resultsView');
    const navControls = document.getElementById('navControls');

    // Upload Form Elements
    const uploadForm = document.getElementById('uploadForm');
    const fileInput = document.getElementById('videoFile');
    const fileNameDisplay = document.getElementById('fileName');
    const numSegmentsInput = document.getElementById('numSegments');
    const numSegVal = document.getElementById('numSegVal');
    
    // Progress Elements
    const progressFill = document.getElementById('progressFill');
    const progressStep = document.getElementById('progressStep');
    const progressPct = document.getElementById('progressPct');

    // UI Updates
    function showView(view) {
        document.querySelectorAll('.view-section').forEach(v => {
            v.classList.remove('active');
            v.classList.add('hidden');
        });
        view.classList.add('active');
        view.classList.remove('hidden');
        
        if (view === uploadView) navControls.classList.add('hidden');
        else navControls.classList.remove('hidden');
    }

    document.getElementById('newRunBtn').addEventListener('click', () => {
        showView(uploadView);
    });

    numSegmentsInput.addEventListener('input', (e) => {
        numSegVal.textContent = e.target.value;
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            fileNameDisplay.textContent = e.target.files[0].name;
            fileNameDisplay.classList.add('file-selected');
        }
    });

    // Form Submission
    uploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const file = fileInput.files[0];
        const youtubeUrl = document.getElementById('youtubeUrl').value.trim();
        
        if (!file && !youtubeUrl) return alert('Please select a video file or paste a YouTube link.');

        const formData = new FormData();
        formData.append('from_lang', document.getElementById('fromLang').value);
        formData.append('to_lang', document.getElementById('toLang').value);
        formData.append('num_segments', numSegmentsInput.value);
        formData.append('min_dur', document.getElementById('minDur').value);
        formData.append('max_dur', document.getElementById('maxDur').value);

        let endpoint = '';
        if (youtubeUrl) {
            formData.append('url', youtubeUrl);
            endpoint = '/api/youtube';
            updateProgress(5, "Connecting to YouTube...");
        } else {
            formData.append('video', file);
            endpoint = '/api/upload';
            updateProgress(5, "Uploading to server...");
        }

        showView(progressView);

        try {
            const res = await fetch(endpoint, {
                method: 'POST',
                body: formData
            });
            const data = await res.json();
            
            if (data.job_id) {
                pollStatus(data.job_id);
            } else {
                throw new Error("Failed to start job");
            }
        } catch (error) {
            alert('Upload failed: ' + error.message);
            showView(uploadView);
        }
    });

    // Polling Logic
    let pollInterval;
    function pollStatus(jobId) {
        if (pollInterval) clearInterval(pollInterval);
        
        pollInterval = setInterval(async () => {
            try {
                const res = await fetch(`/api/status/${jobId}`);
                const status = await res.json();

                updateProgress(status.progress || 0, status.step || "Processing...");

                if (status.status === "success") {
                    clearInterval(pollInterval);
                    renderResults(status.results, status.run_name);
                } else if (status.status === "failed") {
                    clearInterval(pollInterval);
                    alert("Pipeline failed: " + status.error);
                    showView(uploadView);
                }
            } catch (e) {
                console.error("Polling error:", e);
            }
        }, 2000); // poll every 2 seconds
    }

    function updateProgress(percent, text) {
        progressFill.style.width = `${percent}%`;
        progressPct.textContent = `${percent}%`;
        progressStep.textContent = text;
    }

    // Results Rendering
    function renderResults(packages, runName) {
        const grid = document.getElementById('packagesGrid');
        const template = document.getElementById('packageCardTemplate');
        grid.innerHTML = '';

        packages.forEach(pkg => {
            const clone = template.content.cloneNode(true);
            const video = clone.querySelector('.segment-video');
            
            video.src = `/output/${runName}/segment_${pkg.segment_index}/segment_${pkg.segment_index}_clip.mp4`;
            
            clone.querySelector('.segment-idx').textContent = pkg.segment_index + 1;
            clone.querySelector('.segment-time').textContent = `${pkg.start_time.toFixed(1)}s - ${pkg.end_time.toFixed(1)}s`;
            clone.querySelector('.viral-headline').textContent = pkg.viral_headline;
            clone.querySelector('.hook-reason').textContent = pkg.hook_reason;
            clone.querySelector('.ig-caption').textContent = pkg.instagram_caption;

            grid.appendChild(clone);
        });

        showView(resultsView);
    }
});
