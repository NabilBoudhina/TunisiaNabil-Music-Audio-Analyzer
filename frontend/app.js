const T={en:{title:'Understand your sound.',subtitle:'Analyze, compare and document music with reproducible audio measurements.',heroEyebrow:'RESEARCH WORKSPACE · WEB EDITION',brandSubtitle:'Music Audio Analyzer · v1.6.1 Preview',languageLabel:'Language',newAnalysis:'New audio analysis',formats:'Import MP3, WAV, FLAC, OGG or M4A · up to 28 files · 120 MiB total',choose:'Choose audio files',analyze:'Analyze selected files',working:'Analyzing files…',done:'Analysis complete.',failed:'Analysis failed: ',compare:'Reference / Experimental comparison',compareSub:'Compare Barrani with up to five reference tracks in one visual dashboard.',compareBtn:'Build comparison dashboard',referenceLabel:'Reference tracks (select one or more)',experimentalLabel:'Experimental track',library:'Analysis library',librarySub:'Previously analyzed audio files',results:'Analysis results',modules:'Analysis modules',none:'No files selected'},fr:{title:'Comprenez votre son.',subtitle:'Analysez, comparez et documentez la musique avec des mesures reproductibles.',heroEyebrow:'ESPACE DE RECHERCHE · ÉDITION WEB',brandSubtitle:'Analyseur audio musical · v1.6.1 Preview',languageLabel:'Langue',newAnalysis:'Nouvelle analyse audio',formats:'Importer MP3, WAV, FLAC, OGG ou M4A · 28 fichiers maximum · 120 Mio au total',choose:'Choisir des fichiers audio',analyze:'Analyser les fichiers',working:'Analyse en cours…',done:'Analyse terminée.',failed:'Échec : ',compare:'Comparaison référence / expérimental',compareSub:'Comparez Barrani avec jusqu’à cinq morceaux de référence dans un tableau de bord visuel.',compareBtn:'Créer le tableau comparatif',referenceLabel:'Morceaux de référence (sélection multiple)',experimentalLabel:'Morceau expérimental',library:'Bibliothèque d’analyses',librarySub:'Fichiers déjà analysés',results:'Résultats',modules:'Modules d’analyse',none:'Aucun fichier sélectionné'},ar:{title:'افهم صوتك',subtitle:'حلّل الموسيقى وقارنها ووثّق نتائجك بقياسات صوتية قابلة للتكرار.',heroEyebrow:'فضاء البحث الموسيقي · إصدار الويب',brandSubtitle:'محلّل الصوت الموسيقي · الإصدار 1.6.1 التجريبي',languageLabel:'لغة الواجهة',newAnalysis:'تحليل صوتي جديد',formats:'استيراد MP3 أو WAV أو FLAC أو OGG أو M4A · حتى 28 ملفاً · 120 ميغابايت إجمالاً',choose:'اختر ملفات صوتية',analyze:'حلّل الملفات المختارة',working:'جارٍ تحليل الملفات…',done:'اكتمل التحليل.',failed:'فشل التحليل: ',compare:'مقارنة المرجع بالعمل التجريبي',compareSub:'قارن «برّاني» بما يصل إلى خمسة أعمال مرجعية في لوحة مرئية واحدة.',compareBtn:'إنشاء لوحة المقارنة',referenceLabel:'الأعمال المرجعية (اختيار متعدد)',experimentalLabel:'العمل التجريبي',library:'مكتبة التحاليل',librarySub:'الملفات التي سبق تحليلها',results:'نتائج التحليل',modules:'وحدات التحليل',none:'لم يتم اختيار ملفات'}};
Object.assign(T.en,{youtubeUrlLabel:'YouTube song link (optional)',resolveYoutube:'Fetch song details',youtubeUrlHelp:'Fetches public metadata (title, channel and year when available). For audio measurements, upload the audio file above; the link does not download audio.'});
Object.assign(T.fr,{youtubeUrlLabel:'Lien YouTube du morceau (facultatif)',resolveYoutube:'Extraire les informations du morceau',youtubeUrlHelp:'Récupère les métadonnées publiques (titre, chaîne et année si disponibles). Pour mesurer le son, téléversez le fichier audio ci-dessus ; le lien ne télécharge pas le son.'});
Object.assign(T.ar,{youtubeUrlLabel:'رابط الأغنية على YouTube (اختياري)',resolveYoutube:'استخراج بيانات الأغنية',youtubeUrlHelp:'يستخرج الرابط البيانات العامة المتاحة مثل العنوان والقناة والسنة عند توفرها. لتحليل الصوت وقياساته، ارفع الملف الصوتي أعلاه؛ الرابط لا ينزّل الصوت.'});

const $=id=>document.getElementById(id),lang=$('language'),input=$('audioFiles'),btn=$('analyzeBtn');let selected=[];
const MAX_SELECTED_FILES=28,MAX_SELECTED_FILE_BYTES=20*1024*1024,MAX_SELECTED_TOTAL_BYTES=120*1024*1024;

Object.assign(T.en,{projectsTitle:'Research project management',projectsSub:'Create projects, organize analyses and preserve research sessions.',projectName:'Project name',projectDescription:'Project description',createProject:'Create project',selectProject:'Active project',attachAnalyses:'Add analyses to project',multiSelectHint:'Use Ctrl or Shift to select multiple analyses.',attachSelected:'Add selected analyses',sessionTitle:'Save a research analysis session',sessionName:'Session title',sessionPurpose:'Session purpose',sessionNotes:'Methodological notes',saveSession:'Save session',projectContents:'Project contents',savedSessions:'Saved sessions',benchmarkTitle:'Reference benchmark 2020–2025',benchmarkSub:'Link real analyses after importing and analyzing audio; no measurements are fabricated.',noProject:'Create or select a project to begin.',noAnalyses:'No analyses saved yet.',linked:'Linked',notLinked:'Not linked',reference:'Reference',experimental:'Experimental',created:'Project created.',sessionSaved:'Analysis session saved.',analysesAdded:'Analyses added to project.',error:'Error: ',chooseProject:'Select a project first',trackLink:'Link analysis',sessionCount:'sessions',analysisCount:'analyses',runReferenceBenchmark:'Build reference benchmark report',downloadBenchmarkPdf:'Download benchmark PDF',linkedCount:'linked tracks',unlinkedCount:'unlinked tracks'});
Object.assign(T.fr,{projectsTitle:'Gestion des projets de recherche',projectsSub:'Créez des projets, organisez les analyses et conservez les sessions.',projectName:'Nom du projet',projectDescription:'Description du projet',createProject:'Créer le projet',selectProject:'Projet actif',attachAnalyses:'Ajouter des analyses au projet',multiSelectHint:'Utilisez Ctrl ou Maj pour sélectionner plusieurs analyses.',attachSelected:'Ajouter les analyses sélectionnées',sessionTitle:'Enregistrer une session de recherche',sessionName:'Titre de la session',sessionPurpose:'Objectif de la session',sessionNotes:'Notes méthodologiques',saveSession:'Enregistrer la session',projectContents:'Contenu du projet',savedSessions:'Sessions enregistrées',benchmarkTitle:'Corpus de référence 2020–2025',benchmarkSub:'Associez les analyses réelles après import et analyse ; aucune mesure fictive.',noProject:'Créez ou sélectionnez un projet pour commencer.',noAnalyses:'Aucune analyse enregistrée.',linked:'Associée',notLinked:'Non associée',reference:'Référence',experimental:'Expérimental',created:'Projet créé.',sessionSaved:'Session enregistrée.',analysesAdded:'Analyses ajoutées au projet.',error:'Erreur : ',chooseProject:'Sélectionnez un projet',trackLink:'Associer une analyse',sessionCount:'sessions',analysisCount:'analyses',runReferenceBenchmark:'Créer le rapport de référence',downloadBenchmarkPdf:'Télécharger le rapport PDF',linkedCount:'titres associés',unlinkedCount:'titres non associés'});
Object.assign(T.ar,{projectsTitle:'إدارة المشاريع البحثية',projectsSub:'أنشئ مشاريع، ونظّم التحاليل، واحفظ جلسات البحث.',projectName:'اسم المشروع',projectDescription:'وصف المشروع',createProject:'إنشاء مشروع',selectProject:'المشروع النشط',attachAnalyses:'إضافة تحاليل إلى المشروع',multiSelectHint:'يمكن اختيار أكثر من تحليل باستخدام Ctrl أو Shift.',attachSelected:'إضافة التحاليل المختارة',sessionTitle:'حفظ جلسة تحليل بحثية',sessionName:'عنوان الجلسة',sessionPurpose:'هدف الجلسة',sessionNotes:'ملاحظات منهجية',saveSession:'حفظ الجلسة',projectContents:'محتويات المشروع',savedSessions:'الجلسات المحفوظة',benchmarkTitle:'مجموعة المقارنة المرجعية 2020–2025',benchmarkSub:'تُربط التحاليل الفعلية بالأغاني بعد استيرادها وتحليلها؛ لا تُنشأ قياسات افتراضية.',noProject:'أنشئ مشروعاً أو اختر مشروعاً للبدء.',noAnalyses:'لا توجد تحاليل محفوظة بعد.',linked:'مرتبط بتحليل',notLinked:'غير مرتبط',reference:'مرجع',experimental:'تجريبي',created:'تم إنشاء المشروع.',sessionSaved:'تم حفظ جلسة التحليل.',analysesAdded:'تمت إضافة التحاليل إلى المشروع.',error:'خطأ: ',chooseProject:'اختر مشروعاً أولاً',trackLink:'ربط تحليل',sessionCount:'جلسات',analysisCount:'تحاليل',runReferenceBenchmark:'إنشاء تقرير المقارنة المرجعية',downloadBenchmarkPdf:'تحميل التقرير الأكاديمي PDF',linkedCount:'أغانٍ مرتبطة بتحليل',unlinkedCount:'أغانٍ دون تحليل'});
Object.assign(T.en,{reportsTitle:'Academic reports & research data',reportsSub:'Generate an academic PDF for the selected project and export its measurements.',downloadPdf:'Download academic PDF',downloadCsv:'Export project CSV',downloadWorkbook:'Download research workbook'});
Object.assign(T.fr,{reportsTitle:'Rapports académiques et données de recherche',reportsSub:'Générez un rapport PDF du projet sélectionné et exportez ses mesures.',downloadPdf:'Télécharger le rapport PDF',downloadCsv:'Exporter le CSV du projet',downloadWorkbook:'Télécharger le classeur de recherche'});
Object.assign(T.ar,{reportsTitle:'التقارير الأكاديمية والبيانات البحثية',reportsSub:'أنشئ تقرير PDF للمشروع المحدد وصدّر قياساته بصيغة CSV.',downloadPdf:'تحميل التقرير الأكاديمي PDF',downloadCsv:'تصدير بيانات المشروع CSV',downloadWorkbook:'تحميل ملف البيانات Excel'});
Object.assign(T.en,{statisticsTitle:'Statistical analysis & research intelligence',statisticsSub:'Explore measured features across analyses attached to the active project.',runStatistics:'Run statistical analysis'});
Object.assign(T.fr,{statisticsTitle:'Analyse statistique et intelligence de recherche',statisticsSub:'Explorez les mesures des analyses associées au projet actif.',runStatistics:'Lancer l’analyse statistique'});
Object.assign(T.ar,{statisticsTitle:'التحليل الإحصائي والذكاء البحثي',statisticsSub:'استكشف المؤشرات المقاسة في التحاليل المرتبطة بالمشروع النشط.',runStatistics:'تنفيذ التحليل الإحصائي'});
Object.assign(T.en,{extractF0:'Extract F0 contour and note events',phraseAnalysis:'Analyze modal profile over time',modalTimeline:'Windowed modal-profile candidates',phraseWorking:'Analyzing modal profile across time windows…',phraseDone:'Timeline analysis complete',phraseFailed:'Timeline analysis failed: ',noWindows:'No windows contained enough voiced frames.'});
Object.assign(T.fr,{extractF0:'Extraire le contour F0 et les événements de notes',phraseAnalysis:'Analyser le profil modal dans le temps',modalTimeline:'Candidats de profil modal par fenêtres',phraseWorking:'Analyse du profil modal par fenêtres temporelles…',phraseDone:'Analyse temporelle terminée',phraseFailed:'Échec de l’analyse temporelle : ',noWindows:'Aucune fenêtre ne contient suffisamment de trames voisées.'});
Object.assign(T.ar,{extractF0:'استخراج مسار F0 والنغمات',phraseAnalysis:'تحليل الملف المقامي عبر الزمن',modalTimeline:'المرشحون المقاميون ضمن نوافذ زمنية',phraseWorking:'جارٍ تحليل الملف المقامي ضمن نوافذ زمنية…',phraseDone:'اكتمل التحليل الزمني',phraseFailed:'تعذّر التحليل الزمني: ',noWindows:'لا توجد نوافذ كافية ذات إطارات صوتية صالحة.'});

Object.assign(T.en,{melodyResearchTitle:'Jins, intervals & melodic comparison',melodyResearchSub:'Exploratory tools for isolated monophonic melody stems.',melodyResearchWarning:'Use isolated, predominantly monophonic vocal or lead-instrument stems. Outputs are computational candidates, not proof of a maqam or melodic borrowing.',jinsStemLabel:'Stem for jins and interval analysis',melodyRefLabel:'Reference melody stem',melodyCompareLabel:'Melody stem to compare',analyzeJinsBtn:'Analyze jins candidates & intervals',compareMelodiesBtn:'Compare melodic contours'});
Object.assign(T.fr,{melodyResearchTitle:'Jins, intervalles et comparaison mélodique',melodyResearchSub:'Outils exploratoires pour des pistes mélodiques monophoniques isolées.',melodyResearchWarning:'Utilisez des pistes vocales ou mélodiques isolées et principalement monophoniques. Les résultats sont des candidats calculés, pas une preuve de maqâm ou d’emprunt mélodique.',jinsStemLabel:'Piste pour l’analyse des jins et intervalles',melodyRefLabel:'Piste mélodique de référence',melodyCompareLabel:'Piste mélodique à comparer',analyzeJinsBtn:'Analyser les candidats jins et intervalles',compareMelodiesBtn:'Comparer les contours mélodiques'});
Object.assign(T.ar,{melodyResearchTitle:'تحليل الأجناس والمسافات ومقارنة اللحن',melodyResearchSub:'أدوات استكشافية لمسار لحني مستخرج من مسار غنائي معزول.',melodyResearchWarning:'تتطلب هذه الأدوات مسارات غنائية/لحنية معزولة وأحادية الصوت قدر الإمكان. النتائج مرشحات حسابية وليست إثباتاً لمقام أو اقتباس لحني.',jinsStemLabel:'مسار لتحليل الأجناس والمسافات',melodyRefLabel:'المسار اللحني المرجعي',melodyCompareLabel:'المسار اللحني المراد مقارنته',analyzeJinsBtn:'تحليل الأجناس والمسافات',compareMelodiesBtn:'مقارنة المسارين اللحنيين'});




const PLAN_T={
 ar:{trialTitle:'تجريبي',studentTitle:'الطالب',professionalTitle:'المحترف',freePrice:'مجاني',title:'خطط الاشتراك',subtitle:'أسعار مقترحة معروضة بوضوح؛ الاشتراك والدفع غير مفعّلين حالياً.',status:'قيد الإعداد · لا يوجد دفع',currency:'العملة',period:'دورية الاشتراك',monthly:'شهري',annual:'سنوي · دفع مقدّم',free:'مجانية',trialDuration:'7 أيام تجريبية',trial1:'3 تحاليل صوتية خلال الفترة التجريبية',trial2:'مؤشرات LUFS وRMS وTrue Peak وLRA',trial3:'مقارنة مرجعية واحدة وتقرير تجريبي',academic:'أكاديمية',student1:'30 تحليلاً في دورة الفوترة',student2:'مقارنة الأغاني وإعداد التقارير البحثية',student3:'تصدير PDF وCSV',student4:'التحقق من صفة الطالب مطلوب',pro:'للمحترفين',pro1:'120 تحليلاً في دورة الفوترة',pro2:'مقارنة دفعات من الأغاني بمرجع واحد',pro3:'تقارير تقنية متقدمة وسجل المشاريع',pro4:'تصدير النتائج والبيانات',unavailable:'قريباً',disclaimer:'تنبيه: الأسعار والحصص أعلاه نموذج معتمد للتخطيط فقط. الحصص لم تُفعّل تقنياً بعد، ولا توجد حالياً حسابات مدفوعة أو معالجة مدفوعات. لن يتم تحصيل أي مبلغ من هذه الصفحة.'},
 fr:{trialTitle:'Essai',studentTitle:'Étudiant',professionalTitle:'Professionnel',freePrice:'Gratuit',title:'Abonnements',subtitle:'Tarifs proposés à titre indicatif ; abonnement et paiement ne sont pas encore activés.',status:'En préparation · paiement indisponible',currency:'Devise',period:'Périodicité',monthly:'Mensuel',annual:'Annuel · paiement anticipé',free:'Gratuit',trialDuration:'Essai de 7 jours',trial1:'3 analyses audio pendant la période d’essai',trial2:'Mesures LUFS, RMS, True Peak et LRA',trial3:'Une comparaison de référence et un rapport de démonstration',academic:'Académique',student1:'30 analyses par période de facturation',student2:'Comparaison des morceaux et rapports de recherche',student3:'Export PDF et CSV',student4:'Vérification du statut étudiant requise',pro:'Professionnels',pro1:'120 analyses par période de facturation',pro2:'Comparaison de lots de morceaux à une référence',pro3:'Rapports techniques avancés et historique des projets',pro4:'Export des résultats et des données',unavailable:'Bientôt',disclaimer:'Les tarifs et quotas sont indicatifs. Les quotas, abonnements payants et paiements ne sont pas encore activés. Aucun paiement ne sera prélevé depuis cette page.'},
 en:{trialTitle:'Trial',studentTitle:'Student',professionalTitle:'Professional',freePrice:'Free',title:'Subscription plans',subtitle:'Proposed prices for planning; subscriptions and payments are not yet enabled.',status:'In preparation · no payments',currency:'Currency',period:'Billing period',monthly:'Monthly',annual:'Annual · prepaid',free:'Free',trialDuration:'7-day trial',trial1:'3 audio analyses during the trial',trial2:'LUFS, RMS, True Peak and LRA measurements',trial3:'One reference comparison and demo report',academic:'Academic',student1:'30 analyses per billing period',student2:'Track comparisons and research reports',student3:'PDF and CSV export',student4:'Student status verification required',pro:'Professional',pro1:'120 analyses per billing period',pro2:'Batch comparison against one reference track',pro3:'Advanced technical reports and project history',pro4:'Export results and data',unavailable:'Coming soon',disclaimer:'Prices and quotas are planning examples only. Quotas, paid subscriptions and payment processing are not active. No payment will be collected on this page.'}
};
function setLang(c){
 const locale=T[c]||T.en;document.documentElement.lang=c;document.documentElement.dir=c==='ar'?'rtl':'ltr';
 document.querySelectorAll('[data-i18n]').forEach(e=>{const value=locale[e.dataset.i18n];if(value!==undefined)e.textContent=value});
 const plans=PLAN_T[c]||PLAN_T.en;
 document.querySelectorAll('[data-plan-i18n]').forEach(e=>{const value=plans[e.dataset.planI18n];if(value!==undefined)e.textContent=value});
 const langControl=$('language');if(langControl)langControl.setAttribute('aria-label',locale.languageLabel||'Language');
 document.title=c==='ar'?'تونسيانابل · محلّل الصوت الموسيقي v1.6.1':'Tunisianabil Music Audio Analyzer v1.6.1 Preview';
 const period=$('pricingPeriod');if(period&&period.options.length>=2){period.options[0].textContent=plans.monthly;period.options[1].textContent=plans.annual}
 if($('studentPeriod'))$('studentPeriod').textContent=c==='ar'?'/ شهرياً':c==='fr'?'/ mois':'/ month';
 if($('professionalPeriod'))$('professionalPeriod').textContent=c==='ar'?'/ شهرياً':c==='fr'?'/ mois':'/ month';
 if($('fileName')&&!selected.length)$('fileName').textContent=locale.none||plans.free;
}
const savedLanguage=(()=>{try{return localStorage.getItem('tnmaa-language')}catch(_){return null}})();
if(savedLanguage&&['ar','fr','en'].includes(savedLanguage))lang.value=savedLanguage;
lang.addEventListener('change',()=>{try{localStorage.setItem('tnmaa-language',lang.value)}catch(_){};setLang(['ar','fr','en'].includes(lang.value)?lang.value:'ar');loadProjectWorkspace();loadBenchmarks();if(typeof loadExternalTestAnnotations==='function'){loadExternalTestAnnotations();refreshExternalTestReadiness();loadExternalTestRuns()}});
setLang(['ar','fr','en'].includes(lang.value)?lang.value:'ar');
input.onchange=()=>{
 const files=[...input.files],total=files.reduce((sum,file)=>sum+file.size,0);
 selected=[];
 if(files.length>MAX_SELECTED_FILES){
  $('fileName').textContent=lang.value==='ar'?'الحد الأقصى 28 ملفاً في الدفعة الواحدة.':'Maximum 28 files per batch.';
  btn.disabled=true;return;
 }
 const oversized=files.find(file=>file.size>MAX_SELECTED_FILE_BYTES);
 if(oversized){
  $('fileName').textContent=lang.value==='ar'?'حجم الملف الواحد يتجاوز 20 ميغابايت: '+oversized.name:'A file exceeds the 20 MiB per-file limit: '+oversized.name;
  btn.disabled=true;return;
 }
 if(total>MAX_SELECTED_TOTAL_BYTES){
  $('fileName').textContent=lang.value==='ar'?'إجمالي حجم الدفعة يتجاوز 120 ميغابايت.':'Combined batch exceeds the 120 MiB limit.';
  btn.disabled=true;return;
 }
 selected=files;
 $('fileName').textContent=selected.length?selected.map(x=>x.name).join(' · '):T[lang.value].none;
 btn.disabled=!selected.length;
};
const metricLabels={integrated_lufs_ebu_r128:'Integrated Loudness (LUFS)',lra_approx_lu:'LRA (historical approximation)',lra_ebu_tech3342_lu:'LRA (EBU Tech 3342)',true_peak_dbfs_4x:'True Peak (historical 4x estimate)',true_peak_dbtp_16x:'True Peak (dBTP, 16x estimate)',sample_rate_hz:'Sample rate (Hz)',channels:'Channels',duration_seconds:'Duration (s)',sample_peak_dbfs:'Sample Peak (dBFS)',rms_dbfs:'RMS (dBFS)',crest_factor_db:'Crest Factor (dB)',spectral_centroid_hz_mean:'Spectral Centroid (Hz)',spectral_bandwidth_hz_mean:'Spectral Bandwidth (Hz)',spectral_rolloff_85_hz_mean:'Spectral Rolloff 85% (Hz)',spectral_flatness_mean:'Spectral Flatness',estimated_tempo_bpm:'Estimated Tempo (BPM)',stereo_correlation:'Stereo Correlation',mid_rms_dbfs:'Mid RMS (dBFS)',side_rms_dbfs:'Side RMS (dBFS)',side_to_mid_db:'Side / Mid (dB)'};
function cards(target,obj,skip=[]){target.innerHTML='';Object.entries(obj||{}).forEach(([k,v])=>{if(skip.includes(k)||v===null||typeof v==='object')return;let d=document.createElement('div');d.className='metric';let s=document.createElement('span'),n=document.createElement('strong');s.textContent=metricLabels[k]||k.replaceAll('_',' ');n.textContent=typeof v==='number'?Number(v.toFixed(3)):v;d.append(s,n);target.append(d)})}
let analysisCache=[],projectCache=[];
async function refresh(){let r=await fetch('/api/analyses'),items=await r.json();analysisCache=items;$('history').innerHTML='';for(let x of items){let d=document.createElement('div');d.className='history-row';let a=document.createElement('span');a.textContent=`#${x.id} · ${x.file_name}`;let b=document.createElement('button');b.textContent=lang.value==='ar'?'فتح':lang.value==='fr'?'Ouvrir':'Open';b.onclick=()=>openAnalysis(x.id);d.append(a,b);$('history').append(d)}let ref=$('referenceSelect'),exp=$('experimentalSelect');ref.innerHTML='';exp.innerHTML='<option value="">'+(lang.value==='ar'?'اختر العمل التجريبي…':'Select experimental…')+'</option>';const isBarrani=x=>/barrani|برّاني|براني/i.test(x.file_name||'');items.forEach(x=>{let o=document.createElement('option');o.value=x.id;o.textContent=`#${x.id} · ${x.file_name}`;if(!isBarrani(x))ref.append(o);let e=document.createElement('option');e.value=x.id;e.textContent=`#${x.id} · ${x.file_name}`;exp.append(e)});let barrani=items.find(isBarrani);if(barrani){exp.value=String(barrani.id);[...ref.options].forEach(o=>o.selected=true)}updateCompare();loadTimeline(items);await loadProjectWorkspace();await loadBenchmarks()}

function msg(key){return T[lang.value][key]||key}
async function readApiJson(response){
 const raw=await response.text();
 if(!raw.trim()){
  if(response.ok)return {};
  throw new Error('الخادم لم يُرجع بيانات (HTTP '+response.status+'). قد تكون خدمة التحليل توقفت قبل إكمال الطلب. جرّب ملفاً واحداً أولاً، وإذا تكرر الخطأ افحص سجلّات Render.');
 }
 let data;try{data=JSON.parse(raw)}catch{
  const message=raw.replace(/<[^>]*>/g,' ').replace(/\s+/g,' ').trim().slice(0,160);
  throw new Error('استجابة الخادم ليست JSON صالحاً (HTTP '+response.status+')'+(message?': '+message:'')+'. قد تكون الخدمة أعيد تشغيلها أثناء التحليل.');
 }
 if(!response.ok)throw new Error(typeof data.detail==='string'?data.detail:'HTTP '+response.status);
 return data;
}
async function apiJson(url,options={}){
 const headers={...(options.headers||{})};
 if(options.body!==undefined && !(options.body instanceof FormData) && !headers['Content-Type'])headers['Content-Type']='application/json';
 return readApiJson(await fetch(url,{...options,headers}));
}
function selectedAnalysisIds(){return [...$('projectAnalysisSelect').selectedOptions].map(o=>Number(o.value)).filter(Number.isFinite)}
async function loadProjectWorkspace(){try{projectCache=await apiJson('/api/projects');const sel=$('projectSelect'),current=sel.value;sel.innerHTML='<option value="">'+msg('noProject')+'</option>';projectCache.forEach(p=>{const o=document.createElement('option');o.value=p.id;o.textContent=`${p.name} · ${p.analysis_count} ${msg('analysisCount')} · ${p.session_count} ${msg('sessionCount')}`;sel.append(o)});if(projectCache.some(p=>String(p.id)===current))sel.value=current;else if(projectCache.length)sel.value=String(projectCache[0].id);const a=$('projectAnalysisSelect');a.innerHTML='';analysisCache.forEach(x=>{const o=document.createElement('option');o.value=x.id;o.textContent=`#${x.id} · ${x.file_name}`;a.append(o)});$('attachAnalysesBtn').disabled=!sel.value||!analysisCache.length;$('saveSessionBtn').disabled=!sel.value;$('runStatisticsBtn').disabled=!sel.value;await renderSelectedProject()}catch(e){$('projectStatus').textContent=msg('error')+e.message}}
async function renderSelectedProject(){const id=$('projectSelect').value;const pdf=$('projectPdfLink'),csv=$('projectCsvLink');if(pdf){pdf.href=id?`/api/reports/project/${id}.pdf?lang=${lang.value}`:'#';pdf.setAttribute('aria-disabled',id?'false':'true')}if(csv){csv.href=id?`/api/export.csv?project_id=${id}`:'#';csv.setAttribute('aria-disabled',id?'false':'true')}if(!id){$('projectContents').textContent=msg('noProject');$('savedSessions').textContent='—';return}try{const d=await apiJson(`/api/projects/${id}`);$('projectContents').innerHTML='';if(!d.analyses.length)$('projectContents').textContent=msg('noAnalyses');d.analyses.forEach(x=>{const row=document.createElement('div');row.className='history-row';const span=document.createElement('span');span.textContent=`#${x.id} · ${x.file_name}`;const remove=document.createElement('button');remove.className='secondary-btn';remove.textContent='×';remove.title='Remove from project';remove.onclick=async()=>{try{await apiJson(`/api/projects/${id}/analyses/${x.id}`,{method:'DELETE'});await loadProjectWorkspace()}catch(e){$('projectStatus').textContent=msg('error')+e.message}};row.append(span,remove);$('projectContents').append(row)});$('savedSessions').innerHTML='';if(!d.sessions.length)$('savedSessions').textContent='—';d.sessions.forEach(x=>{const row=document.createElement('div');row.className='history-row';const span=document.createElement('span');span.textContent=`${x.title} · ${x.analysis_ids.length} ${msg('analysisCount')}`;const open=document.createElement('button');open.textContent=lang.value==='ar'?'عرض':lang.value==='fr'?'Voir':'View';open.onclick=async()=>{const session=await apiJson(`/api/sessions/${x.id}`);alert(`${session.title}\n${session.purpose}\n\n${session.notes}\n\n${session.analyses.map(a=>`#${a.id} · ${a.file_name}`).join('\n')}`)};row.append(span,open);$('savedSessions').append(row)})}catch(e){$('projectStatus').textContent=msg('error')+e.message}}
$('createProjectBtn').onclick=async()=>{const name=$('projectName').value.trim();if(!name){$('projectStatus').textContent=msg('projectName');return}try{const p=await apiJson('/api/projects',{method:'POST',body:JSON.stringify({name,description:$('projectDescription').value})});$('projectName').value='';$('projectDescription').value='';$('projectStatus').textContent=msg('created');await loadProjectWorkspace();$('projectSelect').value=String(p.id);await renderSelectedProject()}catch(e){$('projectStatus').textContent=msg('error')+e.message}};
$('projectSelect').onchange=()=>{ $('attachAnalysesBtn').disabled=!$('projectSelect').value||!analysisCache.length;$('saveSessionBtn').disabled=!$('projectSelect').value;$('runStatisticsBtn').disabled=!$('projectSelect').value;renderSelectedProject()};
$('attachAnalysesBtn').onclick=async()=>{const id=$('projectSelect').value,ids=selectedAnalysisIds();if(!id||!ids.length)return;try{await apiJson(`/api/projects/${id}/analyses`,{method:'POST',body:JSON.stringify({analysis_ids:ids})});$('projectStatus').textContent=msg('analysesAdded');await loadProjectWorkspace()}catch(e){$('projectStatus').textContent=msg('error')+e.message}};
$('saveSessionBtn').onclick=async()=>{const project_id=Number($('projectSelect').value),title=$('sessionName').value.trim();if(!project_id)return;if(!title){$('projectStatus').textContent=msg('sessionName');return}try{await apiJson('/api/sessions',{method:'POST',body:JSON.stringify({project_id,title,purpose:$('sessionPurpose').value,notes:$('sessionNotes').value,analysis_ids:selectedAnalysisIds()})});$('sessionName').value='';$('sessionPurpose').value='';$('sessionNotes').value='';$('projectStatus').textContent=msg('sessionSaved');await loadProjectWorkspace()}catch(e){$('projectStatus').textContent=msg('error')+e.message}};
function appendStatsTable(host,headers,rows){const table=document.createElement('table');table.className='stats-table';const thead=document.createElement('thead'),tr=document.createElement('tr');headers.forEach(h=>{const th=document.createElement('th');th.textContent=h;tr.append(th)});thead.append(tr);table.append(thead);const tbody=document.createElement('tbody');rows.forEach(row=>{const line=document.createElement('tr');row.forEach(value=>{const td=document.createElement('td');td.textContent=value;line.append(td)});tbody.append(line)});table.append(tbody);host.append(table)}
function renderStatistics(data){const host=$('statisticsResults');host.innerHTML='';const title=document.createElement('h4');title.textContent=`${data.n_analyses} ${lang.value==='ar'?'تحاليل مستخدمة':lang.value==='fr'?'analyses utilisées':'analyses included'}`;host.append(title);const desc=Object.entries(data.descriptive_statistics).map(([name,v])=>[name,v.n,v.mean.toFixed(4),v.standard_deviation_sample===null?'—':v.standard_deviation_sample.toFixed(4),v.median.toFixed(4),v.minimum.toFixed(4),v.maximum.toFixed(4)]);appendStatsTable(host,[lang.value==='ar'?'المؤشر':lang.value==='fr'?'Mesure':'Feature','N','Mean','SD','Median','Min','Max'],desc);const corrTitle=document.createElement('h4');corrTitle.textContent='Pearson correlation';host.append(corrTitle);const featureLabels=data.features.map(x=>x.split('.').slice(-1)[0]);appendStatsTable(host,['Feature',...featureLabels],data.correlations.pearson.matrix.map((row,i)=>[featureLabels[i],...row.map(v=>v===null?'—':Number(v).toFixed(3))]));const spearTitle=document.createElement('h4');spearTitle.textContent='Spearman correlation';host.append(spearTitle);appendStatsTable(host,['Feature',...featureLabels],data.correlations.spearman.matrix.map((row,i)=>[featureLabels[i],...row.map(v=>v===null?'—':Number(v).toFixed(3))]));const pc=document.createElement('h4');pc.textContent='PCA · '+(lang.value==='ar'?'نسبة التباين المفسر':lang.value==='fr'?'Variance expliquée':'Explained variance');host.append(pc);const variance=data.pca.explained_variance_ratio.slice(0,Math.min(3,data.pca.explained_variance_ratio.length)).map((v,i)=>[`PC${i+1}`,(v*100).toFixed(2)+'%']);appendStatsTable(host,['Component','Explained variance'],variance);const cl=document.createElement('h4');cl.textContent=lang.value==='ar'?'التجميع الهرمي':lang.value==='fr'?'Classification hiérarchique':'Hierarchical clustering';host.append(cl);appendStatsTable(host,['Analysis','Cluster'],data.clustering.clusters.map(x=>[x.file_name||`#${x.analysis_id}`,x.cluster]));const notes=document.createElement('ul');notes.className='stats-notes';data.method_notes.forEach(n=>{const li=document.createElement('li');li.textContent=n;notes.append(li)});host.append(notes)}
$('runStatisticsBtn').onclick=async()=>{const id=Number($('projectSelect').value);if(!id)return;$('statisticsStatus').textContent=lang.value==='ar'?'جارٍ تنفيذ التحليل…':'Running statistical analysis…';$('statisticsResults').innerHTML='';try{const result=await apiJson('/api/statistics/analyze',{method:'POST',body:JSON.stringify({project_id:id})});renderStatistics(result);$('statisticsStatus').textContent=lang.value==='ar'?'اكتمل التحليل.':'Analysis complete.'}catch(e){$('statisticsStatus').textContent=msg('error')+e.message}};
async function loadBenchmarks(){try{const sets=await apiJson('/api/benchmarks'),host=$('benchmarkTracks');host.innerHTML='';sets.forEach(set=>{set.tracks.forEach(track=>{const card=document.createElement('div');card.className='benchmark-track';const title=document.createElement('b');title.textContent=`${track.year} · ${track.title}`;const artist=document.createElement('span');artist.textContent=track.artist;const role=document.createElement('small');role.textContent=msg(track.role==='experimental'?'experimental':'reference');const state=document.createElement('small');state.textContent=track.linked_analysis_id?`${msg('linked')}: #${track.linked_analysis_id} · ${track.linked_file_name}`:msg('notLinked');const select=document.createElement('select');const blank=document.createElement('option');blank.value='';blank.textContent='—';select.append(blank);analysisCache.forEach(a=>{const o=document.createElement('option');o.value=a.id;o.textContent=`#${a.id} · ${a.file_name}`;select.append(o)});if(track.linked_analysis_id)select.value=String(track.linked_analysis_id);const link=document.createElement('button');link.className='secondary-btn';link.textContent=msg('trackLink');link.disabled=!analysisCache.length;link.onclick=async()=>{if(!select.value)return;try{await apiJson(`/api/benchmark-tracks/${track.id}/link-analysis`,{method:'POST',body:JSON.stringify({analysis_id:Number(select.value)})});await loadBenchmarks()}catch(e){$('projectStatus').textContent=msg('error')+e.message}};card.append(title,artist,role,state,select,link);host.append(card)})})}catch(e){$('benchmarkTracks').textContent=msg('error')+e.message}}
async function runReferenceBenchmark(){const box=$('referenceBenchmarkResults'),button=$('runReferenceBenchmarkBtn');if(!box||!button)return;button.disabled=true;box.textContent='جارٍ إعداد التقرير من القياسات المحفوظة…';try{const sets=await apiJson('/api/benchmarks');if(!sets.length)throw new Error('No benchmark set');const set=sets[0],report=await apiJson(`/api/benchmarks/${set.benchmark_set.id}/report`);$('referenceBenchmarkCsv').href=`/api/benchmarks/${set.benchmark_set.id}/report.csv`;$('referenceBenchmarkCsv').setAttribute('aria-disabled','false');const pdfLink=$('referenceBenchmarkPdf');if(pdfLink){pdfLink.href=`/api/benchmarks/${set.benchmark_set.id}/report.pdf?lang=ar`;pdfLink.setAttribute('aria-disabled','false');}const metrics=Object.entries(report.reference_summary||{}).map(([name,v])=>`<tr><td>${safeText(name)}</td><td>${v.n}</td><td>${Number(v.mean).toFixed(4)}</td><td>${v.standard_deviation_sample===null?'—':Number(v.standard_deviation_sample).toFixed(4)}</td><td>${Number(v.minimum).toFixed(4)} – ${Number(v.maximum).toFixed(4)}</td></tr>`).join('');const tracks=report.tracks.map(t=>{const status=t.analysis_available?`#${t.linked_analysis_id} · ${safeText(t.linked_file_name)}`:'لا يوجد تحليل مرتبط';const deviations=Object.entries(t.experimental_deviations||{}).slice(0,8).map(([k,v])=>`${safeText(k)}: Δ ${Number(v.difference_from_reference_mean).toFixed(3)} · Z ${v.z_score===null?'—':Number(v.z_score).toFixed(2)}`).join('<br>');return `<div class="history-row"><b>${t.year} · ${safeText(t.title)} · ${safeText(t.role)}</b><span>${status}</span>${deviations?`<small>${deviations}</small>`:''}</div>`}).join('');box.innerHTML=`<h4>${safeText(report.benchmark_set.name)}</h4><div class="metrics"><div class="metric"><span>${safeText(msg('linkedCount'))}</span><strong>${report.linked_track_count}</strong></div><div class="metric"><span>${safeText(msg('unlinkedCount'))}</span><strong>${report.unlinked_track_count}</strong></div><div class="metric"><span>Reference metrics</span><strong>${Object.keys(report.reference_summary).length}</strong></div></div><h4>Reference descriptive statistics</h4><div class="table-wrap"><table><thead><tr><th>Metric</th><th>N</th><th>Mean</th><th>SD</th><th>Min–Max</th></tr></thead><tbody>${metrics||'<tr><td colspan="5">لا توجد قياسات كافية بعد</td></tr>'}</tbody></table></div><h4>Track coverage and experimental deviations</h4>${tracks}<ul>${report.method_notes.map(x=>`<li>${safeText(x)}</li>`).join('')}</ul>`;}catch(e){box.textContent='تعذر إنشاء التقرير: '+e.message;}finally{button.disabled=false;}}
if($('runReferenceBenchmarkBtn'))$('runReferenceBenchmarkBtn').onclick=runReferenceBenchmark;
$('referenceSelect').onchange=updateCompare;$('experimentalSelect').onchange=updateCompare;function updateCompare(){let refs=[...$('referenceSelect').selectedOptions];$('compareBtn').disabled=!refs.length||!$('experimentalSelect').value||refs.some(o=>o.value===$('experimentalSelect').value)}
function safeText(v){return String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
const domainLabels={dynamics:{ar:'الديناميكية والجهارة',fr:'Dynamique et loudness',en:'Dynamics & loudness'},frequency:{ar:'الطيف والترددات',fr:'Spectre et fréquences',en:'Spectrum & frequency'},rhythm:{ar:'الإيقاع',fr:'Rythme',en:'Rhythm'},stereo:{ar:'الصورة الستيريو',fr:'Image stéréo',en:'Stereo image'},tonality:{ar:'التقارب الهارموني (Chroma)',fr:'Profil tonal (Chroma)',en:'Tonal profile (Chroma)'}};
function domainName(k){return domainLabels[k]?.[lang.value]||k}

function profileValue(result, axis){
 const d=result.domains||{};
 if(axis==='tonal') return typeof d.tonality?.chroma_profile_similarity_index_percent==='number'?d.tonality.chroma_profile_similarity_index_percent:(typeof d.tonality?.chroma_cosine_similarity_percent==='number'?d.tonality.chroma_cosine_similarity_percent:null);
 if(axis==='rhythm') return typeof d.rhythm?.mean_relative_agreement_index_percent==='number'?d.rhythm.mean_relative_agreement_index_percent:null;
 const vals=['dynamics','frequency','stereo'].map(k=>d[k]?.mean_relative_agreement_index_percent).filter(v=>typeof v==='number');
 return vals.length?vals.reduce((a,b)=>a+b,0)/vals.length:null;
}

function renderRankings(results){
 const ar=lang.value==='ar';
 const configs=[
  {key:'tonal',title:ar?'تقارب الملف النغمي (Chroma)':'Tonal-profile agreement (Chroma)',note:ar?'ارتباط توزيع فئات النغمات بعد اختبار الإزاحات الاثنتي عشرة؛ لا يقيس تطابق اللحن.':'Circular correlation of pitch-class profiles across 12 shifts; not melody matching.'},
  {key:'rhythm',title:ar?'التقارب الإيقاعي':'Rhythmic agreement',note:ar?'مؤشر استكشافي: BPM مع نصف/ضعف السرعة (50%)، كثافة Onsets (30%)، ومتوسط Tempogram (20%).':'Exploratory index: octave-aware BPM (50%), onset density (30%), mean tempogram (20%).'},
  {key:'mix',title:ar?'تقارب الإنتاج الصوتي':'Production / mix agreement',note:ar?'متوسط مؤشرات الديناميكية والطيف والستيريو بأوزان متساوية.':'Equal-weight mean of dynamics, spectral and stereo indicators.'}
 ];
 const blocks=configs.map(c=>{
  const ranked=results.map(r=>({name:r.reference.file_name,score:profileValue(r,c.key)})).filter(x=>typeof x.score==='number'&&Number.isFinite(x.score)).sort((a,b)=>b.score-a.score);
  const items=ranked.length?ranked.map((x,i)=>`<div class="rank-row"><span class="rank-number">${i+1}</span><div class="rank-main"><b>${safeText(x.name)}</b><div class="rank-track"><i style="width:${Math.max(0,Math.min(100,x.score))}%"></i></div></div><strong>${x.score.toFixed(1)}%</strong></div>`).join(''):`<p class="rank-empty">${ar?'لا توجد قياسات كافية لهذا المحور بعد.':'No comparable measurements available for this axis yet.'}</p>`;
  return `<article class="rank-domain"><div class="rank-heading"><h4>${c.title}</h4><span class="tag">${ar?'ترتيب مستقل':'INDEPENDENT RANKING'}</span></div><div class="rank-list">${items}</div><p class="rank-note">${c.note}</p></article>`;
 }).join('');
 return `<section class="comparative-results"><div class="profile-title"><div><p class="eyebrow">COMPARATIVE RESULTS</p><h3>${ar?'ترتيب المراجع حسب التقارب مع «برّاني»':'Reference ranking against Barrani'}</h3><p class="rank-intro">${ar?'ثلاثة ترتيبات مستقلة؛ لا يوجد ترتيب إجمالي موحّد حتى لا تختفي الفروق بين طبيعة المقاييس.':'Three independent rankings; no single overall rank is calculated, preserving the differences between domains.'}</p></div><span class="tag">3 RANKINGS</span></div><div class="rank-grid">${blocks}</div><p class="profile-caution">${ar?'الترتيب يصف النتائج المتاحة في الملفات المحلّلة فقط. لا يثبت التأثر أو الاقتباس، ولا يمثل حكمًا على الجودة الفنية.':'Rankings describe only available measurements from analyzed files. They do not establish influence or borrowing and are not artistic-quality ratings.'}</p></section>`;
}

function renderInfluenceProfile(results){
 const ar=lang.value==='ar';
 const axes=[
  {key:'tonal',label:ar?'الملف النغمي (Chroma)':'Tonal profile (Chroma)',declared:ar?'مرجع لحني مُعلن: Ya Hasra':'Declared melodic reference: Ya Hasra'},
  {key:'rhythm',label:ar?'التقارب الإيقاعي':'Rhythmic agreement',declared:ar?'مراجع إيقاعية مُعلنة: Araboush وGhariba':'Declared rhythmic references: Araboush & Ghariba'},
  {key:'mix',label:ar?'مؤشرات الميكساج والماسترينغ':'Mix / mastering indicators',declared:ar?'تصريح المنتج: مجموعة المراجع':'Producer statement: reference set'}
 ];
 const rows=results.map(r=>{
  const name=safeText(r.reference.file_name);
  const bars=axes.map(a=>{const v=profileValue(r,a.key);return `<div class="profile-axis"><div class="profile-axis-head"><span>${a.label}</span><b>${v===null?'—':v.toFixed(1)+'%'}</b></div><div class="profile-track"><div class="profile-fill" style="width:${v===null?0:Math.max(0,Math.min(100,v))}%"></div></div></div>`}).join('');
  return `<article class="profile-row"><h4>${name}</h4>${bars}</article>`;
 }).join('');
 return `<section class="influence-profile"><div class="profile-title"><div><p class="eyebrow">INFLUENCE PROFILE</p><h3>${ar?'ملف التقارب بين «برّاني» والمراجع':'Barrani · Reference agreement profile'}</h3></div><span class="tag">3 DOMAINS</span></div><div class="profile-legend"><span><i class="legend-dot measured"></i>${ar?'تقارب وصفي محسوب':'Computed descriptive agreement'}</span><span><i class="legend-dot declared"></i>${ar?'التأثير المصرّح به منفصل':'Declared influence is separate'}</span></div><div class="profile-rows">${rows}</div><div class="declared-grid">${axes.map(a=>`<div><b>${a.label}</b><span>${a.declared}</span></div>`).join('')}</div><p class="profile-caution">${ar?'تنبيه منهجي: Chroma يقيس توزيع طاقة فئات النغمات ولا يقيس تطابق اللحن نفسه. مؤشر الإيقاع مبني هنا على BPM فقط. محور Mix/Mastering هو متوسط متساوي الأوزان لمؤشرات الديناميكية والطيف والستيريو. هذه مؤشرات وصفية استكشافية وليست مقاييس تشابه إدراكي أو دليلاً سببياً على التأثر.':'Method note: Chroma compares pitch-class energy profiles, not melodic transcription. Rhythm agreement here is based on BPM only. Mix/mastering is an equal-weight mean of dynamics, spectral and stereo indices. These are exploratory descriptive indicators, not perceptual similarity measures or causal evidence of influence.'}</p></section>`;
}

function renderFingerprint(results){
 const ar=lang.value==='ar';
 const labels={tempo_bpm:ar?'السرعة الإيقاعية':'Tempo',chroma_entropy_normalized:ar?'تنوع ملف Chroma':'Chroma entropy',low_end_energy_percent:ar?'طاقة الترددات المنخفضة':'Low-end energy',crest_factor_db:ar?'عامل القمة':'Crest factor',stereo_side_to_mid_db:ar?'Side / Mid':'Side / Mid',percussive_to_harmonic_db:ar?'Percussive / Harmonic':'Percussive / harmonic',spectral_contrast_mean:ar?'التباين الطيفي':'Spectral contrast'};
 const units={tempo_bpm:'BPM',chroma_entropy_normalized:'0–1',low_end_energy_percent:'%',crest_factor_db:'dB',stereo_side_to_mid_db:'dB',percussive_to_harmonic_db:'dB',spectral_contrast_mean:'dB'};
 const rows=results.map(r=>{const fp=r.fingerprint||{},ref=fp.reference||{},exp=fp.experimental||{};const name=safeText(r.reference.file_name);const bars=(fp.axes||Object.keys(labels)).map(k=>{const a=ref[k],b=exp[k];if(typeof a!=='number'||typeof b!=='number'||!Number.isFinite(a)||!Number.isFinite(b))return `<div class="fingerprint-row"><span>${labels[k]}</span><small>${ar?'لا تتوفر بيانات كافية':'Insufficient data'}</small></div>`;const scale=Math.max(Math.abs(a),Math.abs(b),1e-9),wa=Math.abs(a)/scale*100,wb=Math.abs(b)/scale*100;return `<div class="fingerprint-row"><div class="fingerprint-label"><b>${labels[k]}</b><span>${a.toFixed(2)} ${units[k]} <i>·</i> ${b.toFixed(2)} ${units[k]}</span></div><div class="fingerprint-pair"><div class="fingerprint-bar reference-bar" style="width:${wa}%"></div><div class="fingerprint-bar experimental-bar" style="width:${wb}%"></div></div></div>`}).join('');return `<article class="fingerprint-card"><h4>${name}</h4>${bars}</article>`}).join('');
 return `<section class="fingerprint-panel"><div class="profile-title"><div><p class="eyebrow">MUSICAL FINGERPRINT</p><h3>${ar?'البصمة الصوتية لكل عمل':'Track-by-track audio fingerprint'}</h3></div><span class="tag">7 FEATURES</span></div><div class="fingerprint-legend"><span><i class="legend-dot measured"></i>${ar?'المرجع':'Reference'}</span><span><i class="legend-dot declared"></i>${ar?'برّاني':'Barrani · Experimental'}</span></div><div class="fingerprint-grid">${rows}</div><p class="profile-caution">${ar?'ملاحظة: الأشرطة تعرض مقدار القيمة المطلقة نسبةً إلى الأكبر داخل كل زوج فقط؛ ليست درجات جودة أو تشابه. تُعرض القيم الخام ووحداتها، وتختلف دلالة الارتفاع من مقياس إلى آخر. Chroma entropy مؤشر لتنوع توزيع فئات النغمات وليس تحليلاً للحن.':'Bars show absolute magnitude relative to the larger value within each pair; they are not quality or similarity scores. Raw values and units are shown. Higher is not inherently better. Chroma entropy describes pitch-class distribution, not melody transcription.'}</p></section>`;
}

function renderComparison(d){
 const expName=safeText(d.experimental.file_name),refName=safeText(d.reference.file_name);let scores='';
 for(const [key,v] of Object.entries(d.domains||{})){
  let score=key==='tonality'?(v.chroma_profile_similarity_index_percent??v.chroma_cosine_similarity_percent):v.mean_relative_agreement_index_percent;
  if(typeof score!=='number')continue;
  let label=key==='tonality'?(lang.value==='ar'?'تشابه ملف Chroma':'Chroma profile similarity'):(lang.value==='ar'?'مؤشر تقارب وصفي':'Descriptive agreement index');
  let top=(v.metric_differences||[]).slice(0,3).map(p=>`<span class="delta-chip">${safeText(p.metric.replaceAll('_',' '))}: <b>${safeText(p.symmetric_difference_percent)}%</b></span>`).join('');
  let all=(v.metric_differences||[]).map(p=>`<div class="delta-item"><strong>${safeText(p.metric.replaceAll('_',' '))}</strong><span>${lang.value==='ar'?'المرجع':'Ref'}: ${safeText(Number(p.reference).toFixed(3))} · ${lang.value==='ar'?'برّاني':'Exp'}: ${safeText(Number(p.experimental).toFixed(3))}<br>Δ ${safeText(p.difference_experimental_minus_reference)} · ${safeText(p.symmetric_difference_percent)}%</span></div>`).join('');
  scores+=`<div class="score-tile"><div class="score-top"><span class="score-name">${safeText(domainName(key))}</span><strong class="score-number">${score.toFixed(1)}%</strong></div><div class="score-track"><div class="score-fill" style="width:${Math.max(0,Math.min(100,score))}%"></div></div><div class="score-caption">${label}</div>${top?`<div class="delta-strip">${top}</div>`:''}${all?`<details class="comparison-details"><summary>${lang.value==='ar'?'عرض الفروق التفصيلية':'Show metric differences'}</summary><div class="delta-list">${all}</div></details>`:''}${key==='tonality'?`<p class="score-caption">${lang.value==='ar'?'تشابه ملف Chroma لا يعني تطابق اللحن أو إثبات التأثير.':'Chroma profile similarity is not melody matching or proof of influence.'}</p>`:''}</div>`;
 }
 const m=d.tonal_sequence_comparison||{},r=d.rhythm_detail_comparison||{};
 const tonalHtml=Object.keys(m).length?`<section class="detail-domain"><h4>${lang.value==='ar'?'التحليل اللحني / النغمي':'Melodic / tonal sequence'}</h4><div class="detail-grid"><div><span>${lang.value==='ar'?'ارتباط ملف النغمات نفسه':'Same pitch-class profile r'}</span><b>${m.same_pitch_class_profile_pearson_r??'—'}</b></div><div><span>${lang.value==='ar'?'أفضل ارتباط بعد الإزاحة':'Best transposition-tolerant r'}</span><b>${m.best_transposition_tolerant_profile_r??'—'}</b></div><div><span>${lang.value==='ar'?'الإزاحة النغمية المختارة':'Best circular shift'}</span><b>${m.best_circular_shift_semitones??'—'} ${lang.value==='ar'?'نصف نغمة':'semitones'}</b></div><div><span>${lang.value==='ar'?'كلفة DTW لتسلسل Chroma':'Chroma sequence DTW cost'}</span><b>${m.chroma_sequence_dtw_mean_cost??'—'}</b></div></div><p class="score-caption">${lang.value==='ar'?'هذه مقارنة لتوزيع فئات النغمات وتسلسل Chroma، وليست استخراجًا للحن الصوتي أو إثباتًا للاقتباس.':'This compares pitch-class profiles and chroma sequence, not a vocal melody transcription or proof of quotation.'}</p></section>`:'';
 const rhythmRows=[];
 if(r.reference_bpm!=null)rhythmRows.push([lang.value==='ar'?'BPM المرجع':'Reference BPM',r.reference_bpm],[lang.value==='ar'?'BPM برّاني':'Barrani BPM',r.experimental_bpm],[lang.value==='ar'?'نسبة السرعة بعد مراعاة نصف/ضعف الزمن':'Tempo ratio after octave adjustment',r.tempo_ratio_after_octave_adjustment]);
 for(const k of ['onset_density_per_second','beat_interval_cv'])if(r[k])rhythmRows.push([k==='onset_density_per_second'?(lang.value==='ar'?'كثافة Onsets / ثانية':'Onset density / sec'):(lang.value==='ar'?'تغيّر فواصل النبض CV':'Beat-interval CV'),`${r[k].reference} → ${r[k].experimental}`]);
 if(r.beat_phase_histogram_cosine!=null)rhythmRows.push([lang.value==='ar'?'تشابه توزيع مراحل النبض':'Beat-phase distribution cosine',r.beat_phase_histogram_cosine]);
 const rhythmHtml=rhythmRows.length?`<section class="detail-domain"><h4>${lang.value==='ar'?'التحليل الإيقاعي':'Rhythm analysis'}</h4><div class="detail-grid">${rhythmRows.map(x=>`<div><span>${safeText(x[0])}</span><b>${safeText(x[1])}</b></div>`).join('')}</div><p class="score-caption">${lang.value==='ar'?'يجب مراجعة BPM ونصف/ضعف السرعة بالاستماع؛ لا نختزل هذه المؤشرات في درجة واحدة.':'Verify BPM and half/double-time by listening; these descriptors are not collapsed into one score.'}</p></section>`:'';
 return `<article class="comparison-card"><div class="comparison-heading"><div><h3>${refName}</h3><p>${lang.value==='ar'?'مقارنة مع العمل التجريبي':'Compared with experimental track'}: <b>${expName}</b></p></div><span class="tag">${lang.value==='ar'?'مقارنة وصفية':'DESCRIPTIVE COMPARISON'}</span></div><div class="comparison-scores">${scores||'<p class="no-score">No comparable feature data.</p>'}</div>${tonalHtml}${rhythmHtml}</article>`;
}
const timelineDefinitions={bpm:{label:'Tempo · BPM',get:d=>d.estimated_tempo_bpm,unit:'BPM'},lufs:{label:'Integrated Loudness',get:d=>d.integrated_lufs_ebu_r128,unit:'LUFS'},centroid:{label:'Spectral Centroid',get:d=>d.spectral_centroid_hz_mean,unit:'Hz'},subbass:{label:'Sub-Bass Energy',get:d=>d.frequency_bands?.sub_bass?.energy_percent??d.frequency_bands?.subbass?.energy_percent,unit:'%'}};
const timelineTracks=[
 {year:2020,name:'Araboush',match:/3arbouch|araboush|عربوش/i,role:'reference'},
 {year:2021,name:'Ya Hasra fi al-Mawdoo',match:/ya.?hasra|hasra.*mawdoo/i,role:'reference'},
 {year:2022,name:'Le Dem',match:/le.?dem/i,role:'reference'},
 {year:2023,name:'Ghariba',match:/ghariba|غريبة/i,role:'reference'},
 {year:2024,name:'Souk',match:/sou[kc]/i,role:'reference'},
 {year:2025,name:'Barrani',match:/barrani|برّاني|براني/i,role:'experimental'}
];
let timelineDetails=[];
function timelineValue(track,key){const item=timelineDetails.find(x=>track.match.test(x.file_name||''));if(!item)return null;const v=timelineDefinitions[key].get(item);return typeof v==='number'&&Number.isFinite(v)?v:null}
function renderTimeline(){const key=$('timelineMetric')?.value||'bpm',def=timelineDefinitions[key],chart=$('timelineChart');if(!chart)return;const points=timelineTracks.map(t=>({...t,value:timelineValue(t,key)}));const refs=points.filter(p=>p.role==='reference'&&p.value!==null),exp=points.find(p=>p.role==='experimental');const available=points.filter(p=>p.value!==null);$('timelineStatus').textContent=lang.value==='ar'?`${available.length} من 6 ملفات لها قياس متاح لهذا المقياس.`:`${available.length} of 6 tracks have a measurement for this metric.`;if(!available.length){chart.innerHTML=`<div class="timeline-empty">${lang.value==='ar'?'لا توجد قياسات بعد. ارفع الملفات الستة وحلّلها، ثم ستظهر القيم الفعلية هنا.':'No measurements yet. Upload and analyze the six tracks to display measured values here.'}</div>`;$('timelineSummary').innerHTML='';return}
 const vals=available.map(p=>p.value),min=Math.min(...vals),max=Math.max(...vals),pad=(max-min||Math.abs(max)*.15||1)*.22,lo=min-pad,hi=max+pad;const W=900,H=250,L=64,R=28,T=24,B=54,plotW=W-L-R,plotH=H-T-B;const x=i=>L+i*plotW/5,y=v=>T+(hi-v)/(hi-lo)*plotH;const grid=[0,1,2,3].map(i=>{const yy=T+i*plotH/3,val=hi-i*(hi-lo)/3;return `<line x1="${L}" y1="${yy}" x2="${W-R}" y2="${yy}" stroke="#263a55" stroke-width="1"/><text x="${L-10}" y="${yy+4}" text-anchor="end" fill="#9eafc5" font-size="10">${val.toFixed(1)}</text>`}).join('');
 const refLine=refs.length>1?`<polyline points="${refs.map(p=>`${x(p.year-2020)},${y(p.value)}`).join(' ')}" fill="none" stroke="#68d5e8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>`:'';
 const markers=points.map(p=>{const xx=x(p.year-2020);if(p.value===null)return `<g><circle cx="${xx}" cy="${T+plotH}" r="5" fill="#263a55" stroke="#7c91a9"/><text x="${xx}" y="${T+plotH+20}" text-anchor="middle" fill="#9eafc5" font-size="10">—</text><text x="${xx}" y="${H-8}" text-anchor="middle" fill="#9eafc5" font-size="11">${p.year}</text></g>`;const yy=y(p.value),color=p.role==='experimental'?'#e6b56f':'#68d5e8';return `<g><circle cx="${xx}" cy="${yy}" r="${p.role==='experimental'?8:6}" fill="${color}" stroke="#0b1929" stroke-width="3"/><text x="${xx}" y="${yy-14}" text-anchor="middle" fill="${color}" font-size="11" font-weight="700">${p.value.toFixed(1)}</text><text x="${xx}" y="${H-8}" text-anchor="middle" fill="${color}" font-size="11" font-weight="700">${p.year}${p.role==='experimental'?' *':''}</text></g>`}).join('');
 chart.innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${def.label} by track year"><text x="${L}" y="14" fill="#9eafc5" font-size="10">${def.unit}</text>${grid}${refLine}${markers}</svg>`;
 $('timelineSummary').innerHTML=points.map(p=>`<div><b>${p.year} · ${safeText(p.name)}${p.role==='experimental'?' · EXPERIMENTAL':''}</b><strong>${p.value===null?'—':p.value.toFixed(2)+' '+def.unit}</strong></div>`).join('');
}
$('timelineMetric').onchange=renderTimeline;
async function loadTimeline(items){const details=await Promise.all(items.map(async x=>{try{const r=await fetch(`/api/analyses/${x.id}`);return r.ok?await r.json():null}catch{return null}}));timelineDetails=details.filter(Boolean);renderTimeline()}
async function analyzeUploadedFile(file,index,total){
 const form=new FormData();form.append('file',file,file.name);form.append('advanced','true');
 const accepted=await readApiJson(await fetch('/api/analyze/jobs',{method:'POST',body:form}));
 if(!accepted.job_id)throw new Error('لم يُرجع الخادم رقم مهمة التحليل.');
 const deadline=Date.now()+60*60*1000;
 while(Date.now()<deadline){
  let jobResponse=null,lastNetworkError=null;
  for(let retry=0;retry<11;retry++){
   try{
    jobResponse=await fetch('/api/analyze/jobs/'+encodeURIComponent(accepted.job_id),{cache:'no-store'});
    if([502,503,504].includes(jobResponse.status)){
     if(retry===10)break;
     $('status').textContent=lang.value==='ar'?'الخادم يعيد التشغيل؛ جارٍ إعادة الاتصال بمهمة التحليل…':'Server restarting; reconnecting to the analysis job…';
     await new Promise(resolve=>setTimeout(resolve,2000));continue;
    }
    break;
   }catch(networkError){
    lastNetworkError=networkError;
    if(retry===10)throw new Error('انقطع الاتصال بالخادم أثناء التحليل. أُبقيت المهمة مسجلة؛ أعد فتح الصفحة وتحقق من مكتبة التحاليل قبل إعادة رفع الملف. ('+String(networkError.message||networkError)+')');
    $('status').textContent=lang.value==='ar'?'انقطع الاتصال مؤقتاً؛ جارٍ استئنافه دون إعادة رفع الملف…':'Temporary connection loss; resuming without re-uploading…';
    await new Promise(resolve=>setTimeout(resolve,2000));
   }
  }
  if(!jobResponse)throw new Error('تعذر استعادة الاتصال بمهمة التحليل: '+String(lastNetworkError?.message||'network unavailable'));
  const job=await readApiJson(jobResponse);
  if(!job.status)throw new Error('لم تُرجع خدمة المهام حالة صالحة.');
  if(job.status==='completed'){
   if(!job.result_analysis_id)throw new Error('اكتملت المهمة دون رقم التحليل المحفوظ.');
   return await apiJson('/api/analyses/'+job.result_analysis_id);
  }
  if(job.status==='failed')throw new Error(String(job.last_error||'فشل العامل في تحليل الملف.').slice(0,500));
  $('status').textContent=lang.value==='ar'?('جارٍ تحليل الملف '+index+'/'+total+': '+file.name+' · '+job.status):('Analyzing file '+index+'/'+total+': '+file.name+' · '+job.status);
  await new Promise(resolve=>setTimeout(resolve,1500));
 }
 throw new Error('انتهت مهلة انتظار التحليل. افحص حالة المهمة قبل إعادة رفع الملف.');
}
btn.onclick=async()=>{
 if(!selected.length)return;
 btn.disabled=true;const completed=[],failed=[];
 try{
  for(let i=0;i<selected.length;i++){
   const file=selected[i];
   $('status').textContent=lang.value==='ar'?('جارٍ إرسال الملف '+(i+1)+'/'+selected.length+' إلى قائمة التحليل…'):('Submitting file '+(i+1)+'/'+selected.length+' to the analysis queue…');
   try{completed.push(await analyzeUploadedFile(file,i+1,selected.length));}
   catch(error){failed.push(file.name+': '+error.message);}
  }
  await refresh();
  if(completed[0])showResult(completed[0]);
  $('status').textContent=failed.length?
   (lang.value==='ar'?('اكتمل تحليل '+completed.length+' من '+selected.length+'. تعذّر تحليل: '+failed.join(' | ')):(completed.length+'/'+selected.length+' completed. Failed: '+failed.join(' | '))):
   (lang.value==='ar'?('اكتمل تحليل '+completed.length+' ملف/ملفات بنجاح.'): (completed.length+' file(s) analyzed successfully.'));
 }catch(e){$('status').textContent=T[lang.value].failed+e.message;}
 finally{btn.disabled=false;}
};
async function openAnalysis(id){let r=await fetch(`/api/analyses/${id}`),d=await r.json();showResult(d)}
function svgBars(items,{unit='',maxValue=null,decimals=2}={}){
 const clean=items.filter(x=>typeof x.value==='number'&&Number.isFinite(x.value));
 if(!clean.length)return `<div class="chart-empty">${lang.value==='ar'?'لا توجد قياسات متاحة للرسم.':'No measurements available for this chart.'}</div>`;
 const max=maxValue??Math.max(...clean.map(x=>Math.abs(x.value)),1);
 return `<div class="bar-chart">${clean.map(x=>{const pct=Math.max(0,Math.min(100,Math.abs(x.value)/max*100));return `<div class="bar-row"><div class="bar-label" title="${safeText(x.label)}">${safeText(x.label)}</div><div class="bar-track"><i style="width:${pct.toFixed(1)}%"></i></div><strong>${x.value.toFixed(decimals)}${unit}</strong></div>`}).join('')}</div>`;
}
function renderResultCharts(d){
 const bands=Object.entries(d.frequency_bands||{}).map(([k,v])=>({label:k.replaceAll('_',' '),value:Number(v.energy_percent)}));
 $('frequencyChart').innerHTML=svgBars(bands,{unit:'%',maxValue:Math.max(1,...bands.map(x=>x.value)),decimals:2});
 const dyn=[['Integrated LUFS',d.integrated_lufs_ebu_r128],['RMS',d.rms_dbfs],['Sample Peak',d.sample_peak_dbfs],[d.true_peak_dbtp_16x!=null?'True Peak (dBTP, 16x)':'True Peak (historical 4x)',d.true_peak_dbtp_16x??d.true_peak_dbfs_4x],['Crest Factor',d.crest_factor_db],[d.lra_ebu_tech3342_lu!=null?'LRA (EBU Tech 3342)':'LRA (historical approximation)',d.lra_ebu_tech3342_lu??d.lra_approx_lu]].map(([label,value])=>({label,value:typeof value==='number'?value:null}));
 $('dynamicsChart').innerHTML=svgBars(dyn,{unit:' dB',maxValue:Math.max(1,...dyn.filter(x=>x.value!==null).map(x=>Math.abs(x.value))),decimals:2});
}
function renderMaqam(d){const m=d.musicology||{};const host=$('maqamCandidates'),profile=$('maqamProfile');if(!host||!profile)return;const ar=lang.value==='ar',fr=lang.value==='fr';$('maqamTitle').textContent=ar?'تحليل المقام والنمط (استكشافي)':fr?'Profil modal / maqâm (exploratoire)':'Maqam / modal profile (exploratory)';$('maqamSubtitle').textContent=ar?'ملف طاقة من 24 درجة ربع صوتية وترتيب مرشحين وفق قوالب مبسطة؛ لا يمثل تحديداً نهائياً للمقام.':fr?'Profil énergétique en 24 divisions et candidats classés par gabarits simplifiés ; ce résultat ne constitue pas une identification définitive.':'24-division pitch-class energy and simplified template ranking; not definitive maqam identification.';if(!m.top_candidates?.length){host.textContent=ar?'لا تتوفر نتيجة للمقام في هذا التحليل.':fr?'Aucun résultat modal disponible.':'No maqam profile available for this analysis.';profile.innerHTML='';$('maqamLimitations').textContent=d.musicology_error||'';return;}host.innerHTML=m.top_candidates.slice(0,5).map((x,i)=>`<div class="maqam-candidate"><span class="maqam-rank">${i+1}</span><strong>${safeText(x.maqam)}</strong><span>${safeText(x.tonic_label)}</span><b>${(x.template_similarity*100).toFixed(1)}%</b></div>`).join('');const vals=m.quartertone_pitch_class_profile||[];const labels=m.pitch_class_labels||[];profile.innerHTML=vals.map((v,i)=>`<div class="maqam-bin" title="${safeText(labels[i]||i)}: ${(v*100).toFixed(2)}%"><i style="height:${Math.max(2,Math.min(100,v*1000))}%"></i><span>${safeText(labels[i]||i)}</span></div>`).join('');const limits=(m.limitations||[]).slice(0,4);$('maqamLimitations').textContent=[m.method,...limits].filter(Boolean).join(' ');}
function showResult(d){$('resultFile').textContent=`#${d.analysis_id} · ${d.file_name}`;const reportLink=$('analysisPdfLink');if(reportLink){reportLink.href=`/api/reports/analysis/${d.analysis_id}.pdf?lang=${lang.value}`;reportLink.textContent=lang.value==='ar'?'تحميل تقرير التحليل PDF':lang.value==='fr'?'Télécharger le rapport PDF':'Download analysis PDF'}cards($('metricGrid'),d);renderResultCharts(d);$('frequencyBands').innerHTML='';Object.entries(d.frequency_bands||{}).forEach(([k,v])=>{let el=document.createElement('div');el.className='metric';el.innerHTML=`<span>${k.replaceAll('_',' ')}</span><strong>${v.relative_energy_db} dB · ${v.energy_percent}%</strong>`;$('frequencyBands').append(el)});let a=d.advanced||{};let m={Estimated_key:a.estimated_key?.key,Key_profile_correlation:a.estimated_key?.profile_correlation,Key_confidence_margin:a.estimated_key?.confidence_margin,Tonnetz_dimensions:a.tonal_features?.tonnetz_mean?.join(' / '),Spectral_contrast_mean:a.spectral_contrast_mean?.join(' / ')};cards($('musicalGrid'),m);renderMaqam(d);cards($('rhythmGrid'),a.rhythm||{});cards($('arrangementGrid'),a.arrangement_indicators||{});$('boundaries').innerHTML='';(a.structure_candidates?.boundary_times_seconds||[]).forEach(x=>{let p=document.createElement('p');p.textContent=`${x.time_seconds}s · novelty ${x.novelty}`;$('boundaries').append(p)});let notes=[...(d.measurement_notes||[]),...(a.limitations||[]),a.estimated_key?.warning,a.structure_candidates?.warning,a.structure_candidates?.methodology].filter(Boolean);$('notes').textContent=notes.join('  |  ');$('results').classList.remove('hidden');$('results').scrollIntoView({behavior:'smooth'})}
$('compareBtn').onclick=async()=>{let ids=[...$('referenceSelect').selectedOptions].map(o=>+o.value),exp=+$('experimentalSelect').value;let host=$('comparisonResult');host.innerHTML='';$('compareBtn').disabled=true;$('compareStatus').textContent=lang.value==='ar'?'جارٍ إنشاء لوحة المقارنة…':'Building comparison dashboard…';try{let results=[];for(let id of ids){let r=await fetch('/api/compare',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({reference_id:id,experimental_id:exp})}),d=await r.json();if(!r.ok)throw Error(d.detail||'Server error');results.push(d)}let first=results[0];let intro=`<div class="comparison-heading"><div><h3>${lang.value==='ar'?'ملخص المقارنة المرئية':'Visual comparison overview'}</h3><p>${lang.value==='ar'?`تمت مقارنة ${results.length} من الأعمال المرجعية مع العمل التجريبي.`:`${results.length} reference tracks compared with the experimental track.`}</p></div></div>`;let note=`<div class="dashboard-note">${safeText(first.caution||'')}<br><br>${safeText(first.methodology||'')}</div>`;host.innerHTML=`<div class="comparison-dashboard">${renderRankings(results)}${renderInfluenceProfile(results)}${renderFingerprint(results)}${intro}${results.map(renderComparison).join('')}${note}</div>`;$('compareStatus').textContent=lang.value==='ar'?'اكتملت المقارنة.':'Comparison complete.'}catch(e){host.textContent=e.message;$('compareStatus').textContent=lang.value==='ar'?'تعذّر إكمال المقارنة.':'Comparison failed.'}finally{updateCompare()}};
refresh().catch(()=>{$('history').textContent='API unavailable. Start the server and reload.'});if('serviceWorker'in navigator)addEventListener('load',()=>navigator.serviceWorker.register('/sw.js').catch(()=>{}));

// Vocal Melody Lab: pYIN is intentionally run on an isolated vocal stem.
let vocalResult=null;
const vocalInput=$('vocalStemFile'), vocalBtn=$('analyzeVocalBtn'), phraseBtn=$('analyzePhraseBtn');
vocalInput.addEventListener('change',()=>{const f=vocalInput.files[0];$('vocalFileName').textContent=f?f.name:'لم يتم اختيار ملف';vocalBtn.disabled=!f;phraseBtn.disabled=!f;});
vocalBtn.onclick=async()=>{
 const f=vocalInput.files[0];if(!f)return;
 vocalBtn.disabled=true;$('vocalStatus').textContent='جارٍ استخراج F0… قد يستغرق التحليل بعض الوقت.';
 try{
  const fd=new FormData();fd.append('file',f);
  const response=await fetch('/api/analyze-vocal-stem',{method:'POST',body:fd});
  const data=await response.json();if(!response.ok)throw Error(data.detail||'Analysis failed');
  vocalResult=data;$('vocalResults').classList.remove('hidden');
  const metrics={
   'Duration (s)':data.duration_s,
   'Voiced frames (%)':data.voiced_frame_percent,
   'Median F0 (Hz)':data.median_f0_hz??'—',
   'F0 range 5–95% (Hz)':data.f0_range_hz?data.f0_range_hz.join(' – '):'—',
   'Note events':data.note_events.length
  };
  cards($('vocalMetrics'),metrics);
  const pts=data.contour.filter(x=>x.f0_hz!==null);
  const box=$('vocalContour');
  if(!pts.length){box.textContent='لم يتم العثور على إطارات غنائية موثوقة. تحقق من أن الملف Vocal Stem واضح وغير متعدد الأصوات.';}
  else{
   const W=960,H=260,L=54,R=18,T=20,B=36;
   const min=Math.max(50,Math.min(...pts.map(x=>x.f0_hz))*0.9),max=Math.max(...pts.map(x=>x.f0_hz))*1.08;
   const duration=data.duration_s;
   const x=t=>L+(t/duration)*(W-L-R), y=v=>T+(max-v)/(max-min)*(H-T-B);
   const path=pts.map((p,i)=>(i?'L':'M')+x(p.time_s).toFixed(1)+','+y(p.f0_hz).toFixed(1)).join(' ');
   const ticks=[0,1,2,3,4].map(i=>{const v=min+(max-min)*i/4,yy=y(v);return `<line x1="${L}" y1="${yy}" x2="${W-R}" y2="${yy}" stroke="#263a55"/><text x="${L-8}" y="${yy+4}" text-anchor="end" fill="#9eafc5" font-size="10">${v.toFixed(0)}</text>`}).join('');
   box.innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Estimated vocal fundamental frequency contour"><text x="${L}" y="12" fill="#9eafc5" font-size="10">F0 · Hz</text>${ticks}<path d="${path}" fill="none" stroke="#68d5e8" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/><text x="${W/2}" y="${H-5}" fill="#9eafc5" text-anchor="middle" font-size="10">Time (seconds)</text></svg>`;
  }
  $('vocalNotes').innerHTML=data.note_events.slice(0,180).map(n=>`<span class="vocal-note-chip">${n.note} · ${n.start_s}s–${n.end_s}s</span>`).join('')||'لا توجد نغمات متصلة كافية لعرضها.';
  $('vocalLimitations').textContent=[data.method,...data.limitations].join(' ');
  $('vocalStatus').textContent=`اكتمل التحليل: ${data.file_name} · ${data.voiced_frame_percent}% إطارات مصنّفة كصوتية.`;
 }catch(e){$('vocalStatus').textContent='تعذّر التحليل: '+e.message;}
 finally{vocalBtn.disabled=false;}
};

phraseBtn.onclick=async()=>{
 const f=vocalInput.files[0];if(!f)return;
 phraseBtn.disabled=true;$('vocalStatus').textContent=T[lang.value].phraseWorking;
 try{
  const fd=new FormData();fd.append('file',f);
  const response=await fetch('/api/musicology/phrase-analysis',{method:'POST',body:fd});
  const data=await response.json();if(!response.ok)throw new Error(data.detail||'Phrase analysis failed');
  $('phraseResults').classList.remove('hidden');
  const rows=data.modal_profile_windows||[];
  $('phraseTimeline').innerHTML=rows.length?rows.map((w,i)=>{const c=w.best_candidate;return `<div class="history-row"><div><b>${w.start_s}s–${w.end_s}s</b><span class="muted"> · ${w.voiced_coverage_percent}% voiced coverage</span></div><div><strong>${safeText(c.maqam)}</strong> · ${safeText(c.tonic_label)} <span class="muted"> · template similarity ${(c.template_similarity*100).toFixed(1)}%</span></div><small>${(w.top_candidates||[]).slice(1).map(x=>`${safeText(x.maqam)} ${safeText(x.tonic_label)} ${(x.template_similarity*100).toFixed(1)}%`).join(' · ')}</small></div>`}).join(''):T[lang.value].noWindows;
  const shifts=data.candidate_profile_shifts||[];
  $('phraseLimitations').textContent=`تغيرات مرشحة بين النوافذ: ${shifts.length}. ${data.method} ${(data.limitations||[]).join(' ')}`;
  if(shifts.length){$('phraseTimeline').insertAdjacentHTML('beforeend',`<h4>Candidate profile shifts</h4>${shifts.map(x=>`<p>${x.time_s}s: ${safeText(x.from_candidate.maqam)} (${safeText(x.from_candidate.tonic_label)}) → ${safeText(x.to_candidate.maqam)} (${safeText(x.to_candidate.tonic_label)})</p>`).join('')}`)}
  $('vocalStatus').textContent=`${T[lang.value].phraseDone}: ${rows.length} windows; ${shifts.length} candidate profile shifts require musical review.`;
 }catch(e){$('vocalStatus').textContent=T[lang.value].phraseFailed+e.message;}
 finally{phraseBtn.disabled=false;}
};

$('downloadVocalCsv').onclick=()=>{
 if(!vocalResult)return;
 const rows=[['time_s','f0_hz','midi','voiced_probability'],...vocalResult.contour.map(p=>[p.time_s,p.f0_hz??'',p.midi??'',p.voiced_probability??''])];
 const csv='\uFEFF'+rows.map(r=>r.join(',')).join('\n');
 const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
 const a=document.createElement('a');a.href=url;a.download='TunisiaNabil_Vocal_F0_Contour.csv';a.click();URL.revokeObjectURL(url);
};


const jinsStemInput=$('jinsStemFile'), jinsAnalyzeBtn=$('analyzeJinsBtn');
jinsAnalyzeBtn.onclick=async()=>{
 const f=jinsStemInput.files[0];if(!f)return;
 jinsAnalyzeBtn.disabled=true;$('melodyResearchStatus').textContent='Analyzing note intervals and jins candidates…';
 try{
  const fd=new FormData();fd.append('file',f);
  const response=await fetch('/api/musicology/melodic-detail',{method:'POST',body:fd});
  const data=await response.json();if(!response.ok)throw new Error(data.detail||'Melodic detail analysis failed');
  const iv=data.interval_analysis, jins=data.jins_candidates;
  $('jinsResearchResults').innerHTML=`<h3>${safeText(data.file_name)} · ${iv.note_count} notes</h3><p><b>Intervals (semitones):</b> ${iv.intervals_semitones.join(', ')}</p><h4>Windowed jins-shape candidates</h4>${(jins.windows||[]).slice(0,30).map(w=>`<div class="history-row"><b>${w.start_s}s–${w.end_s}s</b><span>${w.top_candidates.slice(0,3).map(c=>`${safeText(c.jins_candidate)} · ${(c.template_similarity*100).toFixed(1)}%`).join(' | ')}</span><small>Intervals: ${w.observed_intervals_semitones.join(', ')} semitones</small></div>`).join('')}<p class="note">${(jins.limitations||[]).join(' ')}</p>`;
  $('melodyResearchStatus').textContent='Analysis complete. Candidate labels require expert musical review.';
 }catch(e){$('melodyResearchStatus').textContent='Analysis failed: '+e.message;}
 finally{jinsAnalyzeBtn.disabled=false;}
};

const compareMelodiesBtn=$('compareMelodiesBtn');
compareMelodiesBtn.onclick=async()=>{
 const a=$('melodyReferenceFile').files[0],b=$('melodyComparisonFile').files[0];
 if(!a||!b){$('melodyResearchStatus').textContent='Choose both melody stems before comparing.';return;}
 compareMelodiesBtn.disabled=true;$('melodyResearchStatus').textContent='Comparing melodic interval contours with DTW…';
 try{
  const fd=new FormData();fd.append('reference_file',a);fd.append('comparison_file',b);
  const response=await fetch('/api/musicology/compare-melodies',{method:'POST',body:fd});
  const data=await response.json();if(!response.ok)throw new Error(data.detail||'Melody comparison failed');
  $('melodySimilarityResults').innerHTML=`<h3>Melodic contour comparison</h3><div class="metric"><span>Interval-shape similarity · not probability</span><strong>${(data.interval_shape_similarity*100).toFixed(1)}%</strong></div><p><b>Reference:</b> ${safeText(data.reference_file)} · ${data.reference_note_count} notes</p><p><b>Comparison:</b> ${safeText(data.comparison_file)} · ${data.comparison_note_count} notes</p><p>Normalized interval DTW cost: ${data.normalized_interval_dtw_cost}</p><p>Contour-direction DTW cost: ${data.contour_direction_dtw_cost}</p><p class="note">${safeText(data.interpretation)} ${(data.limitations||[]).join(' ')}</p>`;
  $('melodyResearchStatus').textContent='Comparison complete. Do not interpret similarity as evidence of copying or influence.';
 }catch(e){$('melodyResearchStatus').textContent='Comparison failed: '+e.message;}
 finally{compareMelodiesBtn.disabled=false;}
};

// TNMAA v0.6.0 · interpretable exploratory music-intelligence tools.
const intelligenceFile=$('intelligenceAudioFile'), ornamentFile=$('ornamentStemFile');
const intelligenceBtn=$('runIntelligenceBtn'), ornamentBtn=$('runOrnamentBtn');
if(intelligenceFile) intelligenceFile.onchange=()=>{intelligenceBtn.disabled=!intelligenceFile.files.length;};
if(ornamentFile) ornamentFile.onchange=()=>{ornamentBtn.disabled=!ornamentFile.files.length;};
const rhythmPatternBtn=$('runRhythmPatternBtn');
if(intelligenceFile && rhythmPatternBtn) intelligenceFile.onchange=()=>{intelligenceBtn.disabled=!intelligenceFile.files.length; rhythmPatternBtn.disabled=!intelligenceFile.files.length;};
function renderCandidateList(items){return (items||[]).map(x=>`<span class="tag">${safeText(x.label||`${x.root||''} ${x.quality||''}`)} · ${(Number(x.template_similarity||0)*100).toFixed(1)}%</span>`).join(' ');}
intelligenceBtn.onclick=async()=>{
 const f=intelligenceFile.files[0];if(!f)return;intelligenceBtn.disabled=true;$('intelligenceStatus').textContent='جارٍ تحليل الخصائص الموسيقية…';$('intelligenceResults').innerHTML='';
 try{
  const fd=new FormData();fd.append('file',f);const response=await fetch('/api/intelligence/analyze',{method:'POST',body:fd});const data=await response.json();if(!response.ok)throw new Error(data.detail||'Analysis failed');
  const harmony=data.harmony||{},rhythm=data.rhythm_intelligence||{},timbre=data.timbre_descriptors||{};
  const chordRows=(harmony.timeline||[]).map(w=>`<div class="history-row"><b>${w.start_s}–${w.end_s}s</b><span>${renderCandidateList(w.top_candidates)}</span></div>`).join('');
  const rhythmBars=(rhythm.beat_phase_histogram_8||[]).map((v,i)=>`<div class="metric"><span>Beat phase ${i+1}</span><strong>${(v*100).toFixed(1)}%</strong></div>`).join('');
  const timbreRows=(timbre.windows||[]).slice(0,40).map(w=>`<div class="history-row"><b>${w.start_s}–${w.end_s}s</b><span>Centroid ${w.spectral_centroid_hz_mean} Hz · Flatness ${w.spectral_flatness_mean} · ZCR ${w.zero_crossing_rate_mean}</span><small>MFCC: ${(w.mfcc_mean||[]).slice(0,5).join(', ')}</small></div>`).join('');
  $('intelligenceResults').innerHTML=`<h3>${safeText(data.file_name)} · Harmony candidates</h3><p><b>Global candidates:</b> ${renderCandidateList(harmony.global_chord_candidates)}</p><h4>Windowed chord candidates</h4>${chordRows||'<p>—</p>'}<p class="note">${(harmony.limitations||[]).map(safeText).join(' ')}</p><h3>Rhythm intelligence</h3><div class="metrics"><div class="metric"><span>Estimated BPM</span><strong>${rhythm.estimated_bpm??'—'}</strong></div><div class="metric"><span>Onset density / sec</span><strong>${rhythm.onset_density_per_second??'—'}</strong></div><div class="metric"><span>Median IOI</span><strong>${rhythm.median_inter_onset_interval_s??'—'} s</strong></div><div class="metric"><span>IOI variability</span><strong>${rhythm.inter_onset_interval_cv??'—'}</strong></div></div><h4>Beat-phase distribution</h4><div class="metrics">${rhythmBars}</div><p class="note">${(rhythm.limitations||[]).map(safeText).join(' ')}</p><h3>Timbre descriptors · not instrument identification</h3>${timbreRows}<p class="note">${(timbre.limitations||[]).map(safeText).join(' ')}</p><p class="note">${safeText(data.scope_note||'')}</p>`;
  $('intelligenceStatus').textContent='اكتمل التحليل الاستكشافي. راجع المرشحات بالاستماع والتحليل الموسيقي.';
 }catch(e){$('intelligenceStatus').textContent='تعذّر التحليل: '+e.message;}finally{intelligenceBtn.disabled=false;}
};

rhythmPatternBtn.onclick=async()=>{
 const f=intelligenceFile.files[0];if(!f)return;rhythmPatternBtn.disabled=true;$('intelligenceStatus').textContent='جارٍ تحليل شبكة النبض والإيقاع…';$('rhythmPatternResults').innerHTML='';
 try{
  const fd=new FormData();fd.append('file',f);fd.append('beats_per_bar',$('rhythmMeter').value);fd.append('subdivisions',$('rhythmSubdivision').value);fd.append('reference_pattern',$('rhythmReferencePattern').value);
  const response=await fetch('/api/intelligence/rhythm-pattern',{method:'POST',body:fd});const data=await response.json();if(!response.ok)throw new Error(data.detail||'Rhythm grid analysis failed');
  const cells=(data.grid_profile_normalized||[]).map((v,i)=>`<div class="rhythm-grid-cell">${i+1}<b>${(v*100).toFixed(1)}%</b></div>`).join('');
  const cmp=data.reference_comparison?`<div class="metric"><span>Reference-template cosine similarity</span><strong>${(data.reference_comparison.cosine_similarity*100).toFixed(1)}%</strong></div><p class="note">Best circular shift: ${data.reference_comparison.best_circular_shift_slots} slots. ${safeText(data.reference_comparison.interpretation)}</p>`:'<p class="note">No reference pattern supplied; this is the measured onset-grid profile only.</p>';
  $('rhythmPatternResults').innerHTML=`<h4>${safeText(data.file_name)} · ${data.beats_per_bar_assumed}/bar · ${data.subdivisions_per_beat} subdivisions/beat</h4><div class="metrics"><div class="metric"><span>Detected onsets</span><strong>${data.onset_count}</strong></div><div class="metric"><span>Assigned to grid</span><strong>${data.onsets_assigned_to_beat_grid}</strong></div><div class="metric"><span>Offbeat onset ratio</span><strong>${data.offbeat_onset_ratio==null?'—':(data.offbeat_onset_ratio*100).toFixed(1)+'%'}</strong></div><div class="metric"><span>Beat interval CV</span><strong>${data.beat_interval_cv??'—'}</strong></div></div><h4>Normalized onset grid profile</h4><div class="rhythm-grid-bars">${cells}</div>${cmp}<p class="note">${(data.limitations||[]).map(safeText).join(' ')}</p><p class="note">Method: ${safeText(data.method)}</p>`;
  $('intelligenceStatus').textContent='اكتمل تحليل شبكة الإيقاع الاستكشافي.';
 }catch(e){$('intelligenceStatus').textContent='تعذّر تحليل شبكة الإيقاع: '+e.message;}finally{rhythmPatternBtn.disabled=false;}
};

ornamentBtn.onclick=async()=>{
 const f=ornamentFile.files[0];if(!f)return;ornamentBtn.disabled=true;$('intelligenceStatus').textContent='جارٍ فحص أحداث النغمات بحثاً عن زخارف محتملة…';
 try{
  const fd=new FormData();fd.append('file',f);const response=await fetch('/api/intelligence/ornamentation',{method:'POST',body:fd});const data=await response.json();if(!response.ok)throw new Error(data.detail||'Ornament screening failed');
  const rows=(data.candidates||[]).map(x=>`<div class="history-row"><b>${safeText(x.type)}</b><span>${x.start_s}–${x.end_s}s</span><small>${safeText(x.reason)}</small></div>`).join('');
  $('ornamentResults').innerHTML=`<h3>${safeText(data.file_name)} · ${data.note_event_count} note events</h3><p>Median note duration: ${data.median_note_duration_s}s · Candidate patterns: ${(data.candidates||[]).length}</p>${rows||'<p>لم تُكتشف مرشحات وفق القواعد الحالية؛ هذا لا يعني غياب الزخارف.</p>'}<p class="note">${(data.limitations||[]).map(safeText).join(' ')}</p>`;
  $('intelligenceStatus').textContent='اكتمل الفحص الاستكشافي؛ يلزم التحقق السمعي واليدوي.';
 }catch(e){$('intelligenceStatus').textContent='تعذّر فحص الزخارف: '+e.message;}finally{ornamentBtn.disabled=false;}
};

Object.assign(T.en,{rhythmLabTitle:'Rhythmic Pattern Lab',rhythmLabSub:'Map detected onsets onto an assumed beat grid and optionally compare with your own annotated pattern.',meterLabel:'Assumed beats per bar',subdivisionLabel:'Subdivisions per beat',referencePatternLabel:'Optional reference pattern · comma-separated weights',rhythmPatternHelp:'Leave empty to view the measured grid only. If supplied, enter one non-negative weight per grid slot (beats × subdivisions).',runRhythmPattern:'Analyze rhythmic grid',intelligenceTitle:'Intelligent Music Analysis',intelligenceSub:'Exploratory harmony, rhythm and timbre analysis, plus ornament screening on an isolated melodic stem.',intelligenceFullMix:'Full music mix · Harmony / rhythm / timbre',ornamentStemLabel:'Isolated melodic stem · Optional ornament screening',runIntelligence:'Analyze harmony, rhythm and timbre',runOrnament:'Screen melodic ornament candidates',intelligenceWarningTitle:'Recognition limits:',intelligenceWarning:'Chord, rhythmic and timbral outputs are exploratory candidates, not a final transcription. This release has no trained definitive instrument or Tunisian rhythmic-cycle classifier.'});
Object.assign(T.fr,{rhythmLabTitle:'Laboratoire des motifs rythmiques',rhythmLabSub:'Projeter les attaques détectées sur une grille métrique supposée et comparer facultativement avec votre propre motif annoté.',meterLabel:'Temps supposés par mesure',subdivisionLabel:'Subdivisions par temps',referencePatternLabel:'Motif de référence facultatif · valeurs séparées par des virgules',rhythmPatternHelp:'Laissez vide pour afficher uniquement la grille mesurée. Sinon, saisissez une valeur positive ou nulle par position de grille.',runRhythmPattern:'Analyser la grille rythmique',intelligenceTitle:'Analyse musicale intelligente',intelligenceSub:'Analyse exploratoire de l’harmonie, du rythme et du timbre, avec détection indicative d’ornements sur une piste mélodique isolée.',intelligenceFullMix:'Mixage complet · Harmonie / rythme / timbre',ornamentStemLabel:'Piste mélodique isolée · Analyse facultative des ornements',runIntelligence:'Analyser harmonie, rythme et timbre',runOrnament:'Rechercher des candidats d’ornement',intelligenceWarningTitle:'Limites de reconnaissance :',intelligenceWarning:'Les résultats harmoniques, rythmiques et timbraux sont exploratoires et ne constituent pas une transcription définitive. Cette version ne contient pas de classificateur entraîné pour identifier précisément les instruments ou les cycles rythmiques tunisiens.'});
Object.assign(T.ar,{rhythmLabTitle:'مختبر الأنماط الإيقاعية',rhythmLabSub:'إسقاط الضربات المكتشفة على شبكة إيقاعية مفترضة، مع إمكانية مقارنتها بنمط مرجعي تدخله بنفسك.',meterLabel:'عدد الضربات المفترض في المازورة',subdivisionLabel:'التقسيمات الفرعية لكل ضربة',referencePatternLabel:'نمط مرجعي اختياري · أوزان مفصولة بفواصل',rhythmPatternHelp:'اترك الحقل فارغاً لعرض الشبكة المقاسة فقط. عند إدخال نمط، أضف قيمة غير سالبة لكل خانة (عدد الضربات × التقسيمات).',runRhythmPattern:'تحليل الشبكة الإيقاعية',intelligenceTitle:'التحليل الموسيقي الذكي',intelligenceSub:'تحليل استكشافي للهارموني والإيقاع والخصائص الطيفية، مع فحص الزخارف على مسار لحني معزول.',intelligenceFullMix:'المزيج الموسيقي الكامل · تحليل الهارموني والإيقاع والطابع الصوتي',ornamentStemLabel:'مسار لحني معزول · فحص اختياري للزخارف',runIntelligence:'تحليل الهارموني والإيقاع والخصائص الطيفية',runOrnament:'فحص مرشحات الزخارف اللحنية',intelligenceWarningTitle:'حدود التعرّف:',intelligenceWarning:'مرشحات التآلفات والأنماط الإيقاعية والخصائص الطيفية ليست تفريغاً موسيقياً نهائياً. لا يتضمن هذا الإصدار نموذجاً مدرّباً للتعرف القطعي على الآلات أو الطبوع/الدورات الإيقاعية التونسية.'});


// TNMAA v0.6.2 · human-labelled timbre dataset curation.
const timbreDatasetFile=$('timbreDatasetAudioFile'), saveTimbreAnnotationBtn=$('saveTimbreAnnotationBtn');
if(timbreDatasetFile) timbreDatasetFile.onchange=()=>{saveTimbreAnnotationBtn.disabled=!timbreDatasetFile.files.length;};
async function loadTimbreDataset(){
 try{
  const response=await fetch('/api/dataset/timbre-annotations');const rows=await response.json();if(!response.ok)throw new Error(rows.detail||'Could not load annotations');
  $('timbreDatasetHistory').innerHTML=rows.length?rows.map(r=>`<div class="history-row"><b>#${r.id} · ${safeText(r.instrument_family)} · ${safeText(r.review_status||'pending')}</b><span>${safeText(r.file_name)} · ${r.start_s}s–${r.end_s}s</span><small>${safeText(r.instrument_label||'—')} · ${safeText(r.annotator||'—')} · ${safeText(r.annotation_source)}</small><div class="compare-actions"><button class="secondary-btn dataset-review-btn" data-id="${r.id}" data-status="accepted">${safeText(msg('acceptAnnotation'))}</button><button class="secondary-btn dataset-review-btn" data-id="${r.id}" data-status="rejected">${safeText(msg('rejectAnnotation'))}</button><button class="secondary-btn dataset-review-btn" data-id="${r.id}" data-status="pending">${safeText(msg('resetReview'))}</button></div>${r.reviewer?`<small>${safeText(msg('reviewedBy'))}: ${safeText(r.reviewer)} · ${safeText(r.review_note||'')}</small>`:''}</div>`).join(''):'<p class="note">No manually labelled segments have been saved yet.</p>';
 }catch(e){$('timbreDatasetHistory').textContent='Dataset list unavailable: '+e.message;}
}
function appendRecordingMetadata(fd,prefix){
 const map={recording_title:'RecordingTitle',artist_or_performer:'Performer',country:'Country',region:'Region',tradition:'Tradition',genre:'Genre',subgenre:'Subgenre',recording_year:'Year',source_reference:'SourceReference',rights_status:'Rights',license_name:'License',metadata_notes:'MetadataNotes'};
 Object.entries(map).forEach(([key,suffix])=>{const el=$(prefix+suffix);if(el)fd.append(key,el.value||'');});
}
async function loadRecordingMetadata(){
 const target=$('recordingMetadataHistory');if(!target)return;
 try{const r=await fetch('/api/dataset/recording-metadata');const rows=await r.json();if(!r.ok)throw new Error(rows.detail||'Catalog unavailable');
 target.innerHTML=rows.length?rows.map(x=>`<div class="history-row"><b>${safeText(x.recording_title||'Untitled recording')} · ${safeText(x.genre||'Genre unspecified')}</b><span>${safeText(x.country||'Country unspecified')} · ${safeText(x.tradition||'Tradition unspecified')} · ${safeText(x.dataset_partition)}</span><small>${safeText(x.artist_or_performer||'—')} · ${safeText(x.recording_year||'Year unknown')} · Rights: ${safeText(x.rights_status)}</small></div>`).join(''):'<p class="note">No recording metadata yet. Add a recording above.</p>';
 }catch(e){target.textContent='Catalog unavailable: '+e.message;}
}
saveTimbreAnnotationBtn.onclick=async()=>{
 const f=timbreDatasetFile.files[0];if(!f)return;
 const start=Number($('timbreSegmentStart').value),end=Number($('timbreSegmentEnd').value);
 if(!Number.isFinite(start)||!Number.isFinite(end)||start<0||end-start<.5){$('timbreDatasetStatus').textContent='Select a valid segment of at least 0.5 seconds.';return;}
 saveTimbreAnnotationBtn.disabled=true;$('timbreDatasetStatus').textContent='Extracting acoustic features for the selected segment…';
 try{
  const fd=new FormData();fd.append('file',f);fd.append('start_s',String(start));fd.append('end_s',String(end));fd.append('instrument_family',$('timbreInstrumentFamily').value);fd.append('instrument_label',$('timbreInstrumentLabel').value);fd.append('annotator',$('timbreAnnotator').value);fd.append('annotation_source',$('timbreAnnotationSource').value);fd.append('notes',$('timbreAnnotationNotes').value);appendRecordingMetadata(fd,'training');
  const response=await fetch('/api/dataset/timbre-annotations',{method:'POST',body:fd});const data=await response.json();if(!response.ok)throw new Error(data.detail||'Annotation failed');
  $('timbreDatasetStatus').textContent=`Saved annotation #${data.annotation_id}. Acoustic features extracted; the supplied instrument label remains human-provided.`;
  await loadTimbreDataset();await loadRecordingMetadata();
 }catch(e){$('timbreDatasetStatus').textContent='Could not save annotation: '+e.message;}
 finally{saveTimbreAnnotationBtn.disabled=!timbreDatasetFile.files.length;}
};
async function refreshAnnotationQuality(){
 const target=$('annotationQAResults');$('refreshAnnotationQABtn').disabled=true;
 try{
  const r=await fetch('/api/dataset/annotation-quality');const d=await r.json();if(!r.ok)throw new Error(d.detail||'Quality audit failed');
  const flags=(d.quality_flags||[]).map(x=>`<div class="history-row"><b>#${x.annotation_id} · ${safeText(x.flag.replaceAll('_',' '))}</b><span>${safeText(x.review_status)}</span></div>`).join('');
  const duplicates=(d.exact_duplicate_segments||[]).map(x=>`<div class="history-row"><b>${safeText(msg('duplicateSegment'))}: ${x.start_s}–${x.end_s}s</b><span>IDs ${x.annotation_ids.join(', ')} · ${safeText(x.families.join(', '))}</span></div>`).join('');
  const overlaps=(d.overlapping_different_family_pairs||[]).map(x=>`<div class="history-row"><b>${safeText(msg('overlapReview'))}: ${x.overlap_start_s}–${x.overlap_end_s}s</b><span>IDs ${x.annotation_ids.join(', ')} · ${safeText(x.families.join(' / '))}</span><small>${safeText(x.note)}</small></div>`).join('');
  const family=Object.entries(d.family_counts||{}).map(([k,v])=>`<div class="history-row"><b>${safeText(k)}</b><span>${v}</span></div>`).join('');
  target.innerHTML=`<div class="metrics"><div class="metric"><span>${safeText(msg('annotationSegments'))}</span><strong>${d.annotation_count}</strong></div><div class="metric"><span>${safeText(msg('pendingReview'))}</span><strong>${d.review_status_counts.pending}</strong></div><div class="metric"><span>${safeText(msg('acceptedReview'))}</span><strong>${d.review_status_counts.accepted}</strong></div><div class="metric"><span>${safeText(msg('rejectedReview'))}</span><strong>${d.review_status_counts.rejected}</strong></div></div><h4>${safeText(msg('familyCoverage'))}</h4>${family||'—'}<h4>${safeText(msg('qualityFlags'))}</h4>${flags||'<p class="note">—</p>'}<h4>${safeText(msg('duplicateSegment'))}</h4>${duplicates||'<p class="note">—</p>'}<h4>${safeText(msg('overlapReview'))}</h4>${overlaps||'<p class="note">—</p>'}<p class="note">${safeText(d.method_note)}</p>`;
 }catch(e){target.textContent='Quality audit unavailable: '+e.message;}finally{$('refreshAnnotationQABtn').disabled=false;}
}
$('refreshAnnotationQABtn').onclick=refreshAnnotationQuality;
async function runAnnotatorAgreement(){
 const target=$('annotatorAgreementResults'),btn=$('annotatorAgreementBtn');btn.disabled=true;
 target.textContent=msg('agreementCalculating');
 try{
  const partition=$('agreementPartition').value,labelField=$('agreementLabelLevel').value;const r=await fetch(`/api/dataset/annotator-agreement?partition=${encodeURIComponent(partition)}&label_field=${encodeURIComponent(labelField)}`);const d=await r.json();if(!r.ok)throw new Error(d.detail||'Agreement analysis failed');
  const pairs=(d.pairwise_results||[]).map(x=>`<div class="history-row"><b>${safeText(x.annotator_a)} ↔ ${safeText(x.annotator_b)}</b><span>${safeText(msg('matchedSegments'))}: ${x.matched_segments} · ${safeText(msg('observedAgreement'))}: ${(x.observed_agreement*100).toFixed(1)}%</span><small>Cohen’s κ: ${x.cohen_kappa===null?'—':x.cohen_kappa} · ${safeText(x.status)}</small></div>`).join('');
  target.innerHTML=`<div class="metrics"><div class="metric"><span>${safeText(msg('annotatorCount'))}</span><strong>${d.annotator_count}</strong></div><div class="metric"><span>${safeText(msg('matchedSegments'))}</span><strong>${d.matched_segment_count}</strong></div><div class="metric"><span>${safeText(msg('conflictingVotes'))}</span><strong>${d.excluded_same_annotator_conflicts}</strong></div></div><h4>${safeText(msg('pairwiseAgreement'))}</h4>${pairs||`<p class="note">${safeText(msg('agreementNoOverlap'))}</p>`}<p class="note">${safeText(d.interpretation_note)}</p>`;
 }catch(e){target.textContent='Agreement analysis unavailable: '+e.message;}finally{btn.disabled=false;}
}
$('annotatorAgreementBtn').onclick=runAnnotatorAgreement;
$('timbreDatasetHistory').addEventListener('click',async ev=>{
 const btn=ev.target.closest('.dataset-review-btn');if(!btn)return;
 const reviewer=$('datasetReviewerName').value.trim();if(btn.dataset.status!=='pending'&&!reviewer){$('timbreDatasetStatus').textContent=msg('reviewerRequired');return;}
 btn.disabled=true;try{const body=new URLSearchParams({status:btn.dataset.status,reviewer,review_note:''});const r=await fetch(`/api/dataset/timbre-annotations/${btn.dataset.id}/review`,{method:'PATCH',headers:{'Content-Type':'application/x-www-form-urlencoded'},body});const d=await r.json();if(!r.ok)throw new Error(d.detail||'Review update failed');await loadTimbreDataset();await refreshAnnotationQuality();}catch(e){$('timbreDatasetStatus').textContent=e.message;}finally{btn.disabled=false;}
});
// Initial dataset and QA rendering is deferred until translations are registered.

// v0.7.0 · dataset readiness and recording-grouped baseline evaluation.
const readinessBtn=$('refreshInstrumentReadinessBtn'), baselineBtn=$('runInstrumentBaselineBtn');
async function refreshInstrumentReadiness(){
 readinessBtn.disabled=true;$('instrumentMlStatus').textContent=msg('checkingReadiness');
 try{const r=await fetch('/api/dataset/instrument-readiness');const d=await r.json();if(!r.ok)throw new Error(d.detail||'Readiness check failed');
 const counts=Object.entries(d.class_recording_counts||{}).map(([k,v])=>`<div class="history-row"><b>${safeText(k)}</b><span>${v} ${safeText(msg('distinctRecordings'))}</span></div>`).join('');
 const blockers=(d.blockers||[]).map(x=>`<li>${safeText(x)}</li>`).join('');
 $('instrumentReadinessResults').innerHTML=`<div class="metrics"><div class="metric"><span>${safeText(msg('annotationSegments'))}</span><strong>${d.annotation_segments}</strong></div><div class="metric"><span>${safeText(msg('usableRecordings'))}</span><strong>${d.usable_recording_class_pairs}</strong></div><div class="metric"><span>${safeText(msg('featureDimensions'))}</span><strong>${d.feature_dimensions}</strong></div></div><h4>${safeText(msg('classCoverage'))}</h4>${counts||'<p class="note">—</p>'}${blockers?`<h4>${safeText(msg('dataNeeds'))}</h4><ul>${blockers}</ul>`:''}`;
 $('instrumentMlStatus').textContent=d.status==='ready_for_baseline_evaluation'?msg('datasetReady'):msg('datasetNeedsMore');baselineBtn.disabled=d.status!=='ready_for_baseline_evaluation';
 }catch(e){$('instrumentMlStatus').textContent=msg('error')+e.message;baselineBtn.disabled=true;}finally{readinessBtn.disabled=false;}
}
readinessBtn.onclick=refreshInstrumentReadiness;
baselineBtn.onclick=async()=>{baselineBtn.disabled=true;$('instrumentMlStatus').textContent=msg('evaluatingBaseline');try{const r=await fetch('/api/dataset/instrument-baseline-evaluation',{method:'POST'});const d=await r.json();if(!r.ok)throw new Error(d.detail||'Baseline evaluation failed');const rows=Object.entries(d.per_class_metrics||{}).map(([k,v])=>`<div class="history-row"><b>${safeText(k)}</b><span>Precision ${v.precision} · Recall ${v.recall} · F1 ${v.f1}</span><small>${v.test_recordings} ${safeText(msg('testRecordings'))}</small></div>`).join('');$('instrumentBaselineResults').innerHTML=`<div class="metrics"><div class="metric"><span>Accuracy</span><strong>${d.accuracy}</strong></div><div class="metric"><span>Macro F1</span><strong>${d.macro_f1}</strong></div><div class="metric"><span>${safeText(msg('trainRecordings'))}</span><strong>${d.train_recordings}</strong></div><div class="metric"><span>${safeText(msg('testRecordings'))}</span><strong>${d.test_recordings}</strong></div></div><h4>${safeText(msg('perClassMetrics'))}</h4>${rows}<h4>${safeText(msg('limitations'))}</h4><ul>${(d.limitations||[]).map(x=>`<li>${safeText(x)}</li>`).join('')}</ul>`;$('instrumentMlStatus').textContent=msg('baselineComplete');}catch(e){$('instrumentMlStatus').textContent=msg('error')+e.message;}finally{baselineBtn.disabled=false;}};
const repeatedBtn=$('runInstrumentRepeatedBtn');
repeatedBtn.onclick=async()=>{repeatedBtn.disabled=true;$('instrumentMlStatus').textContent=msg('evaluatingRepeated');try{const r=await fetch('/api/dataset/instrument-repeated-evaluation?repeats=10',{method:'POST'});const d=await r.json();if(!r.ok)throw new Error(d.detail||'Repeated validation failed');const classRows=Object.entries(d.per_class_summary||{}).map(([label,m])=>`<div class="history-row"><b>${safeText(label)}</b><span>F1 ${m.f1.mean} ± ${m.f1.std} · Precision ${m.precision.mean} ± ${m.precision.std} · Recall ${m.recall.mean} ± ${m.recall.std}</span></div>`).join('');const foldRows=(d.folds||[]).map(f=>`<div class="history-row"><b>Repeat ${f.repeat}</b><span>Accuracy ${f.accuracy} · Macro F1 ${f.macro_f1}</span><small>Train ${f.train_recordings} · Test ${f.test_recordings} · leakage-free ${!((f.train_source_hashes||[]).some(x=>(f.test_source_hashes||[]).includes(x)))?'yes':'NO'}</small></div>`).join('');$('instrumentRepeatedResults').innerHTML=`<h4>${safeText(msg('repeatedValidationTitle'))}</h4><div class="metrics"><div class="metric"><span>Accuracy · mean ± SD</span><strong>${d.accuracy.mean} ± ${d.accuracy.std}</strong></div><div class="metric"><span>Macro F1 · mean ± SD</span><strong>${d.macro_f1.mean} ± ${d.macro_f1.std}</strong></div><div class="metric"><span>${safeText(msg('repeats'))}</span><strong>${d.repeats}</strong></div><div class="metric"><span>${safeText(msg('leakageCheck'))}</span><strong>${d.leakage_checks_passed?'PASS':'FAIL'}</strong></div></div><p class="note">${safeText(msg('acceptedOnly'))} · ${safeText(msg('reviewedAccepted'))}: ${d.annotation_policy.review_status_counts.accepted} · ${safeText(msg('excludedPending'))}: ${d.annotation_policy.excluded_pending} · ${safeText(msg('excludedRejected'))}: ${d.annotation_policy.excluded_rejected}</p><h4>${safeText(msg('perClassMetrics'))}</h4>${classRows}<h4>${safeText(msg('foldDetails'))}</h4>${foldRows}<h4>${safeText(msg('limitations'))}</h4><ul>${(d.limitations||[]).map(x=>`<li>${safeText(x)}</li>`).join('')}</ul>`;$('instrumentMlStatus').textContent=msg('repeatedComplete');}catch(e){$('instrumentMlStatus').textContent=msg('error')+e.message;}finally{repeatedBtn.disabled=false;}};
const modelComparisonBtn=$('runInstrumentModelComparisonBtn');
modelComparisonBtn.onclick=async()=>{modelComparisonBtn.disabled=true;$('instrumentMlStatus').textContent=msg('comparingModels');try{const r=await fetch('/api/dataset/instrument-model-comparison?repeats=10',{method:'POST'});const d=await r.json();if(!r.ok)throw new Error(d.detail||'Model comparison failed');const names={nearest_centroid:'Nearest Centroid',knn_3:'k-NN (k=3)',gaussian_nb:'Gaussian Naive Bayes'};const cards=Object.entries(d.models||{}).map(([key,m])=>{const features=(m.feature_importance||[]).slice(0,8).map(f=>{const width=Math.min(100,Math.abs(Number(f.macro_f1_drop_mean)||0)*100);return `<div class="history-row"><b>${safeText(f.feature)}</b><span>Δ Macro-F1 ${f.macro_f1_drop_mean} ± ${f.macro_f1_drop_std}</span><small>${safeText(msg('featureStability'))}: ${f.positive_repeat_fraction} · ${safeText(msg('meanRank'))}: ${f.mean_rank} ± ${f.rank_std}</small><small><span style="display:inline-block;height:6px;width:${width}%;max-width:100%;background:var(--accent,#4b8);border-radius:4px"></span></small></div>`;}).join('');return `<section class="model-benchmark-card"><div class="history-row"><b>${safeText(names[key]||key)}</b><span>Accuracy ${m.accuracy.mean} ± ${m.accuracy.std} · Macro F1 ${m.macro_f1.mean} ± ${m.macro_f1.std}</span><small>${m.folds.length} ${safeText(msg('repeats'))}</small></div><h5>${safeText(msg('featureImportance'))}</h5>${features||'<p class="note">—</p>'}</section>`;}).join('');const order=(d.exploratory_macro_f1_order||[]).map((key,i)=>`<li>${i+1}. ${safeText(names[key]||key)}</li>`).join('');$('instrumentModelComparisonResults').innerHTML=`<h4>${safeText(msg('modelComparisonTitle'))}</h4><p class="note">${safeText(msg('acceptedOnly'))} · ${safeText(msg('leakageCheck'))}: ${d.leakage_checks_passed?'PASS':'FAIL'}</p>${cards}<p class="note">${safeText(msg('featureImportanceNote'))}</p><h4>${safeText(msg('exploratoryOrder'))}</h4><ol>${order}</ol><h4>${safeText(msg('limitations'))}</h4><ul>${(d.limitations||[]).map(x=>`<li>${safeText(x)}</li>`).join('')}</ul>`;$('instrumentMlStatus').textContent=msg('modelComparisonComplete');}catch(e){$('instrumentMlStatus').textContent=msg('error')+e.message;}finally{modelComparisonBtn.disabled=false;}};

refreshInstrumentReadiness();

Object.assign(T.en,{timbreDatasetTitle:'Timbre & Instrument Dataset Lab',timbreDatasetSub:'Build an auditable dataset of manually labelled audio segments and reproducible acoustic features.',timbreDatasetWarningTitle:'Method note:',timbreDatasetWarning:'TNMAA does not automatically identify instruments here. You assign the label after listening; the app extracts a feature vector for the selected segment. Only analyze recordings you have rights to use.',timbreDatasetAudio:'Audio file for a labelled segment',segmentStart:'Segment start (seconds)',segmentEnd:'Segment end (seconds)',instrumentFamily:'Instrument / source family',instrumentLabel:'Instrument name / description',annotatorName:'Researcher / annotator',annotationSource:'Label evidence source',annotationNotes:'Annotation notes',saveTimbreAnnotation:'Extract features & save label',exportTimbreDataset:'Export dataset CSV'});
Object.assign(T.fr,{timbreDatasetTitle:'Laboratoire de données de timbre et d’instruments',timbreDatasetSub:'Constituez un jeu de données vérifiable de segments annotés manuellement et de caractéristiques acoustiques reproductibles.',timbreDatasetWarningTitle:'Note méthodologique :',timbreDatasetWarning:'TNMAA ne reconnaît pas automatiquement les instruments ici. Vous attribuez l’étiquette après écoute ; le logiciel extrait les caractéristiques du segment choisi. Analysez uniquement des enregistrements que vous êtes autorisé à utiliser.',timbreDatasetAudio:'Fichier audio du segment à annoter',segmentStart:'Début du segment (secondes)',segmentEnd:'Fin du segment (secondes)',instrumentFamily:'Famille de l’instrument / source',instrumentLabel:'Nom / description de l’instrument',annotatorName:'Chercheur / annotateur',annotationSource:'Source de validation de l’étiquette',annotationNotes:'Notes d’annotation',saveTimbreAnnotation:'Extraire les caractéristiques et enregistrer',exportTimbreDataset:'Exporter le jeu de données CSV'});
Object.assign(T.ar,{timbreDatasetTitle:'مختبر بيانات الطابع الصوتي والآلات',timbreDatasetSub:'إنشاء مجموعة بيانات قابلة للتوثيق من مقاطع معنونة يدوياً وخصائص صوتية قابلة لإعادة التحليل.',timbreDatasetWarningTitle:'تنبيه منهجي:',timbreDatasetWarning:'لا يتعرف TNMAA هنا على الآلات تلقائياً. أنت تحدد التسمية بعد الاستماع، ويستخرج البرنامج متجه الخصائص للمقطع المختار. حلّل فقط التسجيلات التي تملك حق استخدامها.',timbreDatasetAudio:'ملف صوتي للمقطع المراد تدوينه',segmentStart:'بداية المقطع (ثانية)',segmentEnd:'نهاية المقطع (ثانية)',instrumentFamily:'عائلة الآلة / المصدر',instrumentLabel:'اسم الآلة / الوصف',annotatorName:'اسم الباحث / المدوّن',annotationSource:'مصدر التحقق من التسمية',annotationNotes:'ملاحظات التدوين',saveTimbreAnnotation:'استخراج الخصائص وحفظ التسمية',exportTimbreDataset:'تصدير مجموعة البيانات CSV'});


Object.assign(T.en,{instrumentMlTitle:'Instrument Recognition Model Readiness',instrumentMlSub:'Check dataset balance and evaluate a baseline without splitting segments from the same source recording across train and test.',refreshReadiness:'Check dataset readiness',runInstrumentBaseline:'Evaluate baseline model',instrumentMlWarning:'This is an initial Nearest Centroid baseline on your dataset, not a professional instrument recognizer. Segments are grouped by source-file hash before splitting to prevent recording leakage.',checkingReadiness:'Checking dataset readiness…',distinctRecordings:'distinct recording(s)',annotationSegments:'Annotation segments',usableRecordings:'Recording/class pairs',featureDimensions:'Feature dimensions',classCoverage:'Recording coverage by family',dataNeeds:'Data collection needed',datasetReady:'Dataset meets the minimum gate for baseline evaluation.',datasetNeedsMore:'More independently recorded examples are needed before evaluation.',evaluatingBaseline:'Evaluating grouped baseline…',baselineComplete:'Baseline evaluation completed. Review the limitations before interpreting the scores.',trainRecordings:'Training recordings',testRecordings:'Test recordings',perClassMetrics:'Per-class metrics',limitations:'Limitations'});
Object.assign(T.fr,{instrumentMlTitle:'Préparation du modèle de reconnaissance des instruments',instrumentMlSub:'Évaluez l’équilibre du jeu de données sans répartir des segments du même enregistrement entre apprentissage et test.',refreshReadiness:'Vérifier la préparation des données',runInstrumentBaseline:'Évaluer le modèle de base',instrumentMlWarning:'Il s’agit d’une première base Nearest Centroid sur vos données, pas d’un système professionnel de reconnaissance. Les segments sont regroupés par empreinte du fichier source avant la séparation afin d’éviter les fuites.',checkingReadiness:'Vérification du jeu de données…',distinctRecordings:'enregistrement(s) distinct(s)',annotationSegments:'Segments annotés',usableRecordings:'Paires enregistrement/classe',featureDimensions:'Dimensions des caractéristiques',classCoverage:'Couverture par famille',dataNeeds:'Données supplémentaires nécessaires',datasetReady:'Le jeu de données satisfait le seuil minimal.',datasetNeedsMore:'Des enregistrements indépendants supplémentaires sont nécessaires.',evaluatingBaseline:'Évaluation du modèle de base…',baselineComplete:'Évaluation terminée. Consultez les limites avant d’interpréter les scores.',trainRecordings:'Enregistrements d’apprentissage',testRecordings:'Enregistrements de test',perClassMetrics:'Mesures par classe',limitations:'Limites'});
Object.assign(T.ar,{instrumentMlTitle:'مختبر جاهزية نموذج التعرّف على الآلات',instrumentMlSub:'فحص توازن مجموعة البيانات وتقييم نموذج أولي دون توزيع مقاطع التسجيل نفسه بين التدريب والاختبار.',refreshReadiness:'فحص جاهزية البيانات',runInstrumentBaseline:'تقييم النموذج الأساسي',instrumentMlWarning:'هذا تقييم أولي بخوارزمية Nearest Centroid على بياناتك، وليس نظاماً احترافياً للتعرف على الآلات. تُجمع المقاطع حسب بصمة الملف الأصلي قبل التقسيم لمنع تسرب التسجيل نفسه بين التدريب والاختبار.',checkingReadiness:'جارٍ فحص جاهزية البيانات…',distinctRecordings:'تسجيلات مستقلة',annotationSegments:'المقاطع المدوّنة',usableRecordings:'أزواج التسجيل/الفئة',featureDimensions:'أبعاد الخصائص',classCoverage:'تغطية التسجيلات حسب العائلة',dataNeeds:'البيانات المطلوبة لاستكمال التدريب',datasetReady:'تستوفي البيانات الحد الأدنى للتقييم الأولي.',datasetNeedsMore:'نحتاج إلى تسجيلات مستقلة إضافية قبل التقييم.',evaluatingBaseline:'جارٍ تقييم النموذج الأولي…',baselineComplete:'اكتمل التقييم. راجع حدود المنهجية قبل تفسير النتائج.',trainRecordings:'تسجيلات التدريب',testRecordings:'تسجيلات الاختبار',perClassMetrics:'المؤشرات حسب الفئة',limitations:'حدود التقييم'});


// TNMAA v0.7.1 · annotation quality assurance and human review.
Object.assign(T.en,{runAnnotatorAgreement:'Calculate annotator agreement',agreementPartition:'Dataset partition',agreementLabelLevel:'Label level',agreementCalculating:'Calculating agreement…',annotatorCount:'Annotators',matchedSegments:'Matched segments',observedAgreement:'Observed agreement',conflictingVotes:'Conflicting votes excluded',pairwiseAgreement:'Pairwise agreement (Cohen’s kappa)',agreementNoOverlap:'No shared segments between two annotators yet.',annotationQA:'Annotation quality & review',annotationQASub:'Audit metadata, duplicate segments and potentially conflicting overlapping labels.',reviewerName:'Reviewer name',refreshAnnotationQA:'Run quality audit',acceptAnnotation:'Accept',rejectAnnotation:'Reject',resetReview:'Reset to pending',reviewedBy:'Reviewed by',pendingReview:'Pending review',acceptedReview:'Accepted',rejectedReview:'Rejected',familyCoverage:'Label coverage by family',qualityFlags:'Metadata and review flags',duplicateSegment:'Duplicate time range',overlapReview:'Overlapping labels to verify',reviewerRequired:'Enter the reviewer name before accepting or rejecting.'});
Object.assign(T.fr,{runAnnotatorAgreement:'Calculer l’accord entre annotateurs',agreementPartition:'Partition du jeu de données',agreementLabelLevel:'Niveau d’étiquette',agreementCalculating:'Calcul de l’accord…',annotatorCount:'Annotateurs',matchedSegments:'Segments correspondants',observedAgreement:'Accord observé',conflictingVotes:'Votes contradictoires exclus',pairwiseAgreement:'Accord par paire (kappa de Cohen)',agreementNoOverlap:'Aucun segment commun entre deux annotateurs pour le moment.',annotationQA:'Qualité des annotations et validation',annotationQASub:'Vérifier les métadonnées, les segments dupliqués et les étiquettes qui se chevauchent.',reviewerName:'Nom du réviseur',refreshAnnotationQA:'Lancer le contrôle qualité',acceptAnnotation:'Accepter',rejectAnnotation:'Rejeter',resetReview:'Remettre en attente',reviewedBy:'Révisé par',pendingReview:'En attente',acceptedReview:'Accepté',rejectedReview:'Rejeté',familyCoverage:'Répartition par famille',qualityFlags:'Alertes de métadonnées et de validation',duplicateSegment:'Plage temporelle dupliquée',overlapReview:'Chevauchements à vérifier',reviewerRequired:'Saisissez le nom du réviseur avant de valider ou rejeter.'});
Object.assign(T.ar,{runAnnotatorAgreement:'حساب اتفاق المدوّنين',agreementPartition:'مجموعة البيانات',agreementLabelLevel:'مستوى التسمية',agreementCalculating:'جارٍ حساب الاتفاق…',annotatorCount:'عدد المدوّنين',matchedSegments:'المقاطع المشتركة',observedAgreement:'الاتفاق المرصود',conflictingVotes:'تسميات متعارضة مستبعدة',pairwiseAgreement:'الاتفاق الثنائي (كابا كوهين)',agreementNoOverlap:'لا توجد بعد مقاطع مشتركة بين مدوّنين اثنين.',annotationQA:'جودة التدوين والمراجعة البشرية',annotationQASub:'فحص البيانات الوصفية والمقاطع المكررة والتسميات المتداخلة التي قد تتطلب التحقق.',reviewerName:'اسم المراجع',refreshAnnotationQA:'تنفيذ فحص الجودة',acceptAnnotation:'قبول',rejectAnnotation:'رفض',resetReview:'إعادة إلى قيد المراجعة',reviewedBy:'راجعه',pendingReview:'قيد المراجعة',acceptedReview:'مقبول',rejectedReview:'مرفوض',familyCoverage:'توزيع التسميات حسب العائلة',qualityFlags:'تنبيهات البيانات والمراجعة',duplicateSegment:'نطاق زمني مكرر',overlapReview:'تداخلات تحتاج إلى التحقق',reviewerRequired:'أدخل اسم المراجع قبل القبول أو الرفض.'});

loadTimbreDataset();
refreshAnnotationQuality();

// v0.8.0 · repeated grouped validation of human-accepted instrument annotations.
Object.assign(T.en,{runInstrumentRepeated:'Repeated model validation (10 repeats)',evaluatingRepeated:'Running repeated recording-group validation…',repeatedValidationTitle:'Repeated grouped validation · accepted labels only',repeats:'Repeats',leakageCheck:'Recording leakage check',acceptedOnly:'Only human-accepted annotations included',reviewedAccepted:'Accepted',excludedPending:'Pending excluded',excludedRejected:'Rejected excluded',foldDetails:'Repeat-level results',repeatedComplete:'Repeated grouped validation completed. Interpret mean and standard deviation as split-sensitivity estimates, not external generalization.'});
Object.assign(T.fr,{runInstrumentRepeated:'Validation répétée du modèle (10 répétitions)',evaluatingRepeated:'Validation répétée par enregistrement en cours…',repeatedValidationTitle:'Validation groupée répétée · étiquettes acceptées uniquement',repeats:'Répétitions',leakageCheck:'Contrôle de fuite entre enregistrements',acceptedOnly:'Seules les annotations validées par un humain sont incluses',reviewedAccepted:'Acceptées',excludedPending:'En attente exclues',excludedRejected:'Rejetées exclues',foldDetails:'Résultats par répétition',repeatedComplete:'Validation groupée terminée. La moyenne et l’écart-type décrivent la sensibilité au découpage, pas la généralisation externe.'});
Object.assign(T.ar,{runInstrumentRepeated:'التحقق المتكرر من النموذج (10 مرات)',evaluatingRepeated:'جارٍ تنفيذ التحقق المتكرر حسب التسجيل…',repeatedValidationTitle:'التحقق المتكرر حسب التسجيل · التسميات المقبولة فقط',repeats:'عدد التكرارات',leakageCheck:'فحص تسرب التسجيلات',acceptedOnly:'تم إدراج التدوينات المقبولة بشرياً فقط',reviewedAccepted:'مقبولة',excludedPending:'معلّقة مستبعدة',excludedRejected:'مرفوضة مستبعدة',foldDetails:'نتائج كل تكرار',repeatedComplete:'اكتمل التحقق المتكرر. المتوسط والانحراف المعياري يصفان حساسية النتائج للتقسيم، ولا يثبتان القدرة على التعميم خارج مجموعة البيانات.'});


// V0.8.1 · side-by-side baseline algorithm comparison.
Object.assign(T.en,{runModelComparison:'Compare classification algorithms',comparingModels:'Comparing baseline algorithms on identical grouped splits…',modelComparisonTitle:'Exploratory model comparison · accepted labels only',exploratoryOrder:'Exploratory Macro-F1 ordering',modelComparisonComplete:'Model comparison completed. Treat the ordering as exploratory, not final model selection.',featureImportance:'Held-out permutation feature importance (top 8)',featureImportanceNote:'Positive Δ Macro-F1 means shuffling the feature reduced the score. Negative values can occur. Correlated features and small test groups make this exploratory, not causal or universal.'});
Object.assign(T.fr,{runModelComparison:'Comparer les algorithmes de classification',comparingModels:'Comparaison des modèles sur les mêmes partitions groupées…',modelComparisonTitle:'Comparaison exploratoire des modèles · étiquettes acceptées uniquement',exploratoryOrder:'Classement exploratoire selon le Macro-F1',modelComparisonComplete:'Comparaison terminée. Le classement est exploratoire et ne constitue pas une sélection finale du modèle.',featureImportance:'Importance des caractéristiques par permutation (8 premières)',featureImportanceNote:'Un Δ Macro-F1 positif signifie que le mélange de la caractéristique a réduit le score. Des valeurs négatives sont possibles. Les caractéristiques corrélées et les petits groupes de test rendent cette analyse exploratoire, non causale et non universelle.'});
Object.assign(T.ar,{runModelComparison:'مقارنة خوارزميات التصنيف',comparingModels:'جارٍ مقارنة الخوارزميات على تقسيمات التسجيلات نفسها…',modelComparisonTitle:'مقارنة استكشافية للنماذج · التسميات المقبولة فقط',exploratoryOrder:'ترتيب استكشافي حسب Macro-F1',modelComparisonComplete:'اكتملت مقارنة النماذج. الترتيب استكشافي ولا يمثل اختياراً نهائياً للنموذج.',featureImportance:'أهمية الخصائص باختبار التبديل (أهم 8 خصائص)',featureImportanceNote:'القيمة الموجبة لـ Δ Macro-F1 تعني أن تبديل الخاصية خفّض النتيجة. قد تظهر قيم سالبة أيضاً. ترابط الخصائص وصغر مجموعات الاختبار يجعلان التحليل استكشافياً لا سببياً ولا قابلاً للتعميم تلقائياً.'});


// V0.8.3 · repeat-level stability diagnostics for permutation importance.
Object.assign(T.en,{featureStability:'Positive repeats',meanRank:'Mean rank'});
Object.assign(T.fr,{featureStability:'Répétitions positives',meanRank:'Rang moyen'});
Object.assign(T.ar,{featureStability:'نسبة التكرارات الموجبة',meanRank:'متوسط الترتيب'});


// V0.9.0 · isolated external recording collection and fixed holdout evaluation.
Object.assign(T.en,{
 externalTestTitle:'Independent external test collection',
 externalTestSub:'A separate collection of recordings that never enters model fitting.',
 externalTestWarningTitle:'Research protocol:',
 externalTestWarning:'Use independent recordings not present in the training collection. Do not use this collection to tune or select models. Only human-reviewed accepted annotations are evaluated.',
 externalAudio:'External test audio file', saveExternalAnnotation:'Save to external test collection',
 refreshExternal:'Check external test readiness', runExternalEvaluation:'Run external evaluation',
 externalReviewer:'External test reviewer', externalSaved:'External annotation saved as pending review.',
 externalReady:'External collection is ready for a fixed evaluation.', externalNeedsData:'External test collection needs more accepted independent recordings.',
 externalEvaluating:'Evaluating fixed external collection…', externalComplete:'External evaluation completed. Keep this collection frozen.',
 externalAnnotationReview:'Review external annotation', externalNoRows:'No external test annotations have been added.',
 externalMetrics:'External test metrics', externalWarningSmall:'At least three independent external recordings per class are recommended.',
 externalBlocked:'External evaluation is not ready', sourceOverlap:'Training / external source overlap',
 externalTraining:'Training recordings', externalRecordings:'External recordings', missingClasses:'Missing external classes',
 externalFrozenNote:'Do not use these external results for model selection or tuning.'
});
Object.assign(T.fr,{
 externalTestTitle:'Collection externe indépendante de test',
 externalTestSub:'Une collection séparée qui ne participe jamais à l’entraînement.',
 externalTestWarningTitle:'Protocole de recherche :',
 externalTestWarning:'Utilisez des enregistrements indépendants de la collection d’entraînement. N’utilisez pas cette collection pour régler ou sélectionner les modèles. Seules les annotations humaines acceptées sont évaluées.',
 externalAudio:'Fichier audio externe', saveExternalAnnotation:'Enregistrer dans la collection externe',
 refreshExternal:'Vérifier la préparation du test externe', runExternalEvaluation:'Lancer l’évaluation externe',
 externalReviewer:'Évaluateur du test externe', externalSaved:'Annotation externe enregistrée en attente de révision.',
 externalReady:'La collection externe est prête pour une évaluation fixe.', externalNeedsData:'La collection externe nécessite davantage d’enregistrements indépendants acceptés.',
 externalEvaluating:'Évaluation de la collection externe…', externalComplete:'Évaluation externe terminée. Conservez cette collection figée.',
 externalAnnotationReview:'Réviser l’annotation externe', externalNoRows:'Aucune annotation externe ajoutée.',
 externalMetrics:'Mesures du test externe', externalWarningSmall:'Au moins trois enregistrements externes indépendants par classe sont recommandés.',
 externalBlocked:'Évaluation externe non prête', sourceOverlap:'Chevauchement des sources entraînement / test',
 externalTraining:'Enregistrements d’entraînement', externalRecordings:'Enregistrements externes', missingClasses:'Classes externes manquantes',
 externalFrozenNote:'N’utilisez pas ces résultats externes pour sélectionner ou régler les modèles.'
});
Object.assign(T.ar,{
 externalTestTitle:'مجموعة الاختبار الخارجي المستقلة',
 externalTestSub:'مجموعة منفصلة من التسجيلات لا تدخل مطلقاً في تدريب النموذج.',
 externalTestWarningTitle:'بروتوكول البحث:',
 externalTestWarning:'استخدم تسجيلات مستقلة غير موجودة في مجموعة التدريب. لا تستخدم هذه المجموعة لضبط النماذج أو اختيارها. لا تدخل التقييم إلا التدوينات المقبولة بعد المراجعة البشرية.',
 externalAudio:'ملف صوتي للاختبار الخارجي', saveExternalAnnotation:'حفظ في مجموعة الاختبار الخارجي',
 refreshExternal:'فحص جاهزية الاختبار الخارجي', runExternalEvaluation:'تشغيل التقييم الخارجي',
 externalReviewer:'اسم مراجع الاختبار الخارجي', externalSaved:'حُفظ التدوين الخارجي وهو في انتظار المراجعة.',
 externalReady:'مجموعة الاختبار الخارجي جاهزة للتقييم المستقل.', externalNeedsData:'تحتاج مجموعة الاختبار الخارجي إلى مزيد من التسجيلات المستقلة المقبولة.',
 externalEvaluating:'جارٍ تقييم المجموعة الخارجية الثابتة…', externalComplete:'اكتمل التقييم الخارجي. حافظ على هذه المجموعة دون تعديل.',
 externalAnnotationReview:'مراجعة التدوين الخارجي', externalNoRows:'لم تتم إضافة تدوينات للاختبار الخارجي.',
 externalMetrics:'مؤشرات الاختبار الخارجي', externalWarningSmall:'يوصى بثلاثة تسجيلات خارجية مستقلة على الأقل لكل فئة.',
 externalBlocked:'التقييم الخارجي غير جاهز', sourceOverlap:'تداخل مصادر التدريب والاختبار',
 externalTraining:'تسجيلات التدريب', externalRecordings:'التسجيلات الخارجية', missingClasses:'الفئات الخارجية الناقصة',
 externalFrozenNote:'لا تستخدم نتائج الاختبار الخارجي لاختيار النماذج أو ضبطها.'
});

const externalFile=$('externalTestAudioFile'), saveExternalBtn=$('saveExternalTestAnnotationBtn');
if(externalFile) externalFile.onchange=()=>{saveExternalBtn.disabled=!externalFile.files.length;};

async function loadExternalTestAnnotations(){
 const target=$('externalTestHistory');
 try{
  const r=await fetch('/api/dataset/external-test-annotations');const rows=await r.json();if(!r.ok)throw new Error(rows.detail||'Could not load external annotations');
  target.innerHTML=rows.length?rows.map(row=>`<div class="history-row"><b>#${row.id} · ${safeText(row.instrument_family)} · ${safeText(row.review_status)}</b><span>${safeText(row.file_name)} · ${row.start_s}s–${row.end_s}s</span><small>${safeText(row.instrument_label||'—')} · ${safeText(row.annotator||'—')} · ${safeText(row.annotation_source)}</small><div class="compare-actions"><button class="secondary-btn external-review-btn" data-id="${row.id}" data-status="accepted">${safeText(msg('acceptAnnotation'))}</button><button class="secondary-btn external-review-btn" data-id="${row.id}" data-status="rejected">${safeText(msg('rejectAnnotation'))}</button><button class="secondary-btn external-review-btn" data-id="${row.id}" data-status="pending">${safeText(msg('resetReview'))}</button></div>${row.reviewer?`<small>${safeText(msg('reviewedBy'))}: ${safeText(row.reviewer)} · ${safeText(row.review_note||'')}</small>`:''}</div>`).join(''):`<p class="note">${safeText(msg('externalNoRows'))}</p>`;
 }catch(e){target.textContent='External dataset unavailable: '+e.message;}
}

async function refreshExternalTestReadiness(){
 const btn=$('refreshExternalTestBtn'), run=$('runExternalTestBtn');btn.disabled=true;
 try{
  const r=await fetch('/api/dataset/external-test-readiness');const d=await r.json();if(!r.ok)throw new Error(d.detail||'Readiness check failed');
  const counts=Object.entries(d.external_recordings_by_training_class||{}).map(([label,count])=>`<div class="history-row"><b>${safeText(label)}</b><span>${count} ${safeText(msg('externalRecordings'))}</span></div>`).join('');
  const missing=(d.missing_external_classes||[]).map(safeText).join(', ');
  $('externalTestReadiness').innerHTML=`<div class="metrics"><div class="metric"><span>${safeText(msg('externalTraining'))}</span><strong>${d.training_classes.length}</strong></div><div class="metric"><span>${safeText(msg('externalRecordings'))}</span><strong>${d.external_source_recordings}</strong></div><div class="metric"><span>${safeText(msg('pendingReview'))}</span><strong>${d.review_status_counts.pending}</strong></div><div class="metric"><span>${safeText(msg('acceptedReview'))}</span><strong>${d.review_status_counts.accepted}</strong></div><div class="metric"><span>${safeText(msg('sourceOverlap'))}</span><strong>${d.source_hash_overlap_count}</strong></div></div><h4>${safeText(msg('classCoverage'))}</h4>${counts||'—'}${missing?`<p class="note">${safeText(msg('missingClasses'))}: ${missing}</p>`:''}<p class="note">${(d.notes||[]).map(safeText).join(' ')}</p>`;
  run.disabled=d.status!=='ready_for_external_evaluation';
  $('externalTestStatus').textContent=d.status==='ready_for_external_evaluation'?msg('externalReady'):msg('externalNeedsData');
 }catch(e){run.disabled=true;$('externalTestStatus').textContent=msg('error')+e.message;}
 finally{btn.disabled=false;}
}
$('refreshExternalTestBtn').onclick=async()=>{await refreshExternalTestReadiness();await loadExternalTestAnnotations();};

saveExternalBtn.onclick=async()=>{
 const f=externalFile.files[0];if(!f)return;
 const start=Number($('externalTestStart').value),end=Number($('externalTestEnd').value);
 if(!Number.isFinite(start)||!Number.isFinite(end)||start<0||end-start<.5){$('externalTestStatus').textContent='Select a valid segment of at least 0.5 seconds.';return;}
 saveExternalBtn.disabled=true;$('externalTestStatus').textContent='Extracting features for independent external recording…';
 try{
  const fd=new FormData();fd.append('file',f);fd.append('start_s',String(start));fd.append('end_s',String(end));
  fd.append('instrument_family',$('externalTestFamily').value);fd.append('instrument_label',$('externalTestLabel').value);
  fd.append('annotator',$('externalTestAnnotator').value);fd.append('annotation_source',$('externalTestSource').value);fd.append('notes',$('externalTestNotes').value);appendRecordingMetadata(fd,'external');
  const r=await fetch('/api/dataset/external-test-annotations',{method:'POST',body:fd});const d=await r.json();if(!r.ok)throw new Error(d.detail||'External annotation failed');
  $('externalTestStatus').textContent=msg('externalSaved')+' #'+d.annotation_id;
  await loadExternalTestAnnotations();await loadRecordingMetadata();await refreshExternalTestReadiness();
 }catch(e){$('externalTestStatus').textContent=msg('error')+e.message;}
 finally{saveExternalBtn.disabled=!externalFile.files.length;}
};

$('externalTestHistory').addEventListener('click',async ev=>{
 const btn=ev.target.closest('.external-review-btn');if(!btn)return;
 const reviewer=$('externalTestReviewer').value.trim();
 if(btn.dataset.status!=='pending'&&!reviewer){$('externalTestStatus').textContent=msg('reviewerRequired');return;}
 btn.disabled=true;
 try{
  const body=new URLSearchParams({status:btn.dataset.status,reviewer,review_note:''});
  const r=await fetch(`/api/dataset/external-test-annotations/${btn.dataset.id}/review`,{method:'PATCH',headers:{'Content-Type':'application/x-www-form-urlencoded'},body});
  const d=await r.json();if(!r.ok)throw new Error(d.detail||'Review update failed');
  await loadExternalTestAnnotations();await refreshExternalTestReadiness();
 }catch(e){$('externalTestStatus').textContent=e.message;}finally{btn.disabled=false;}
});

$('runExternalTestBtn').onclick=async()=>{
 const btn=$('runExternalTestBtn');btn.disabled=true;$('externalTestStatus').textContent=msg('externalEvaluating');
 try{
  const r=await fetch('/api/dataset/external-test-evaluation',{method:'POST'});const d=await r.json();if(!r.ok)throw new Error(d.detail||'External evaluation failed');
  const cards=Object.entries(d.models||{}).map(([name,model])=>{
   const rows=Object.entries(model.per_class_metrics||{}).map(([label,metric])=>`<div class="history-row"><b>${safeText(label)}</b><span>Precision ${metric.precision} · Recall ${metric.recall} · F1 ${metric.f1}</span></div>`).join('');
   return `<section class="model-benchmark-card"><h4>${safeText(name.replaceAll('_',' '))}</h4><div class="metrics"><div class="metric"><span>Accuracy</span><strong>${model.accuracy}</strong></div><div class="metric"><span>Macro F1</span><strong>${model.macro_f1}</strong></div></div><h5>${safeText(msg('externalMetrics'))}</h5>${rows}<h5>Confusion matrix</h5><pre>${safeText(JSON.stringify(model.confusion_matrix,null,2))}</pre></section>`;
  }).join('');
  const warnings=(d.warnings||[]).map(x=>`<li>${safeText(x)}</li>`).join('');
  $('externalTestResults').innerHTML=`<p class="note">${safeText(d.evaluation)}</p><div class="metrics"><div class="metric"><span>${safeText(msg('externalTraining'))}</span><strong>${d.training_source_recordings}</strong></div><div class="metric"><span>${safeText(msg('externalRecordings'))}</span><strong>${d.external_source_recordings}</strong></div><div class="metric"><span>${safeText(msg('featureDimensions'))}</span><strong>${d.feature_dimensions}</strong></div></div>${cards}<p class="note">${safeText(msg('externalFrozenNote'))}</p>${warnings?`<ul>${warnings}</ul>`:''}`;
  $('externalTestStatus').textContent=msg('externalComplete');
 }catch(e){$('externalTestStatus').textContent=msg('error')+e.message;}
 finally{btn.disabled=false;await refreshExternalTestReadiness();}
};

async function loadExternalTestRuns(){
 try{
  const r=await fetch('/api/dataset/external-test-runs');const rows=await r.json();if(!r.ok)throw new Error(rows.detail||'Could not load external run history');
  $('externalTestRunHistory').innerHTML=rows.length?`<h4>${safeText(msg('externalRunHistory'))}</h4>`+rows.map(run=>`<div class="history-row"><b>Run #${run.run_id} · ${safeText(run.created_at)}</b><span>${run.training_source_recordings} ${safeText(msg('externalTraining'))} · ${run.external_source_recordings} ${safeText(msg('externalRecordings'))}</span><small>${Object.entries(run.model_metrics||{}).map(([name,v])=>`${safeText(name)}: Accuracy ${v.accuracy}, Macro-F1 ${v.macro_f1}`).join(' · ')}</small></div>`).join(''):'';
 }catch(e){$('externalTestRunHistory').textContent='Run history unavailable: '+e.message;}
}

loadExternalTestAnnotations();
refreshExternalTestReadiness();
loadExternalTestRuns();

Object.assign(T.en,{externalRunHistory:'External evaluation run history'});
Object.assign(T.fr,{externalRunHistory:'Historique des évaluations externes'});
Object.assign(T.ar,{externalRunHistory:'سجل عمليات التقييم الخارجي'});

// V0.9.1 · global dataset cultural taxonomy and recording provenance.
Object.assign(T.en,{recordingMetadataTitle:'Recording cultural and provenance metadata',recordingTitle:'Recording title',performer:'Artist / performer',country:'Country',region:'Region',tradition:'Musical tradition',genre:'Genre',subgenre:'Subgenre',recordingYear:'Recording year',sourceReference:'Source reference / URL',rightsStatus:'Rights status',licenseName:'License name',metadataNotes:'Provenance notes',globalCatalogTitle:'Tunisian & global recording catalog',exportProvenance:'Export provenance CSV'});
Object.assign(T.fr,{recordingMetadataTitle:'Métadonnées culturelles et provenance',recordingTitle:'Titre de l’enregistrement',performer:'Artiste / interprète',country:'Pays',region:'Région',tradition:'Tradition musicale',genre:'Genre',subgenre:'Sous-genre',recordingYear:'Année d’enregistrement',sourceReference:'Référence / URL',rightsStatus:'Statut des droits',licenseName:'Nom de la licence',metadataNotes:'Notes de provenance',globalCatalogTitle:'Catalogue tunisien et mondial',exportProvenance:'Exporter les métadonnées CSV'});
Object.assign(T.ar,{recordingMetadataTitle:'البيانات الثقافية والتوثيقية للتسجيل',recordingTitle:'عنوان التسجيل',performer:'الفنان / المؤدي',country:'البلد',region:'الإقليم',tradition:'التقليد الموسيقي',genre:'النمط الموسيقي',subgenre:'النمط الفرعي',recordingYear:'سنة التسجيل',sourceReference:'مرجع المصدر / الرابط',rightsStatus:'حالة الحقوق',licenseName:'اسم الترخيص',metadataNotes:'ملاحظات توثيقية',globalCatalogTitle:'فهرس التسجيلات التونسي والعالمي',exportProvenance:'تصدير البيانات التوثيقية CSV'});
loadRecordingMetadata();

// V0.9.3 · human-reviewed multi-label instrument presence and grouped baseline.
async function loadMultiInstrumentLabels(){
 const target=$('multiLabelHistory');if(!target)return;
 try{const r=await fetch('/api/dataset/multi-instrument-labels');const rows=await r.json();if(!r.ok)throw new Error(rows.detail||'Could not load multi-instrument labels');
 target.innerHTML=rows.length?rows.map(x=>`<div class="history-row"><b>#${x.id} · Segment #${x.annotation_id} · ${safeText(x.instrument_label)}</b><span>${safeText(x.file_name)} · ${x.start_s}s–${x.end_s}s · ${safeText(x.review_status)}</span><small>Confidence ${x.confidence} · Segment review ${safeText(x.segment_review_status)} · ${safeText(x.annotator||'—')}</small><div class="compare-actions"><button class="secondary-btn multi-label-review" data-id="${x.id}" data-status="accepted">قبول التسمية</button><button class="secondary-btn multi-label-review" data-id="${x.id}" data-status="rejected">رفض التسمية</button><button class="secondary-btn multi-label-review" data-id="${x.id}" data-status="pending">إعادة للمراجعة</button></div>${x.evidence_note?`<small>${safeText(x.evidence_note)}</small>`:''}</div>`).join(''):'<p class="note">لا توجد تسميات متعددة الآلات بعد.</p>';
 }catch(e){target.textContent='تعذر تحميل التسميات: '+e.message;}
}
async function refreshMultiInstrumentReadiness(){
 const btn=$('refreshMultiReadinessBtn');btn.disabled=true;$('multiLabelStatus').textContent='جارٍ فحص مجموعة البيانات…';
 try{const r=await fetch('/api/dataset/multi-instrument-readiness');const d=await r.json();if(!r.ok)throw new Error(d.detail||'Readiness failed');
 const counts=Object.entries(d.label_recording_counts||{}).map(([label,n])=>`<div class="history-row"><b>${safeText(label)}</b><span>${n} تسجيلات مستقلة</span></div>`).join('');
 $('multiLabelReadiness').innerHTML=`<div class="metrics"><div class="metric"><span>المقاطع المقبولة</span><strong>${d.accepted_segment_annotations}</strong></div><div class="metric"><span>أبعاد الخصائص</span><strong>${d.feature_dimensions}</strong></div><div class="metric"><span>التسميات المعلّقة</span><strong>${d.label_review_counts.pending}</strong></div></div><h4>تغطية الآلات حسب التسجيلات المستقلة</h4>${counts||'<p class="note">—</p>'}${(d.blockers||[]).length?`<ul>${d.blockers.map(x=>`<li>${safeText(x)}</li>`).join('')}</ul>`:''}${(d.warnings||[]).length?`<h4>تسميات غير جاهزة بعد</h4><ul>${d.warnings.map(x=>`<li>${safeText(x)}</li>`).join('')}</ul>`:''}`;
 $('multiLabelStatus').textContent=d.status==='ready_for_exploratory_multilabel_baseline'?'البيانات جاهزة لتقييم استكشافي متعدد التسميات.':'البيانات تحتاج إلى تسجيلات مستقلة ومراجعة بشرية إضافية.';$('runMultiBaselineBtn').disabled=d.status!=='ready_for_exploratory_multilabel_baseline';
 }catch(e){$('multiLabelStatus').textContent='خطأ: '+e.message;$('runMultiBaselineBtn').disabled=true;}finally{btn.disabled=false;}
}
$('saveMultiLabelBtn').onclick=async()=>{
 const annotationId=Number($('multiLabelAnnotationId').value),label=$('multiLabelInstrument').value.trim(),confidence=Number($('multiLabelConfidence').value);
 if(!Number.isInteger(annotationId)||annotationId<1||!label||!Number.isFinite(confidence)||confidence<0||confidence>1){$('multiLabelStatus').textContent='أدخل رقم مقطع صحيحاً واسم آلة ودرجة ثقة بين 0 و1.';return;}
 const btn=$('saveMultiLabelBtn');btn.disabled=true;try{const fd=new FormData();fd.append('annotation_id',String(annotationId));fd.append('instrument_label',label);fd.append('confidence',String(confidence));fd.append('annotator',$('multiLabelAnnotator').value);fd.append('evidence_note',$('multiLabelEvidence').value);const r=await fetch('/api/dataset/multi-instrument-labels',{method:'POST',body:fd});const d=await r.json();if(!r.ok)throw new Error(d.detail||'Save failed');$('multiLabelStatus').textContent=`تمت إضافة التسمية #${d.label_id} وهي قيد المراجعة ولا تدخل التقييم بعد.`;$('multiLabelInstrument').value='';$('multiLabelEvidence').value='';await loadMultiInstrumentLabels();await refreshMultiInstrumentReadiness();}catch(e){$('multiLabelStatus').textContent='خطأ: '+e.message;}finally{btn.disabled=false;}
};
$('refreshMultiLabelsBtn').onclick=loadMultiInstrumentLabels;
$('refreshMultiReadinessBtn').onclick=refreshMultiInstrumentReadiness;
$('multiLabelHistory').addEventListener('click',async ev=>{const btn=ev.target.closest('.multi-label-review');if(!btn)return;const reviewer=$('multiLabelReviewer').value.trim();if(btn.dataset.status!=='pending'&&!reviewer){$('multiLabelStatus').textContent='أدخل اسم المراجع قبل القبول أو الرفض.';return;}btn.disabled=true;try{const fd=new URLSearchParams({status:btn.dataset.status,reviewer,review_note:''});const r=await fetch(`/api/dataset/multi-instrument-labels/${btn.dataset.id}/review`,{method:'PATCH',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:fd});const d=await r.json();if(!r.ok)throw new Error(d.detail||'Review failed');await loadMultiInstrumentLabels();await refreshMultiInstrumentReadiness();}catch(e){$('multiLabelStatus').textContent='خطأ: '+e.message;}finally{btn.disabled=false;}});
$('runMultiBaselineBtn').onclick=async()=>{const btn=$('runMultiBaselineBtn');btn.disabled=true;$('multiLabelStatus').textContent='جارٍ تنفيذ التقييم مع فصل التسجيلات حسب بصمة المصدر…';try{const r=await fetch('/api/dataset/multi-instrument-baseline-evaluation',{method:'POST'});const d=await r.json();if(!r.ok)throw new Error(d.detail||'Evaluation failed');const rows=Object.entries(d.per_label_metrics||{}).map(([label,m])=>`<div class="history-row"><b>${safeText(label)}</b><span>Precision ${m.precision} · Recall ${m.recall} · F1 ${m.f1}</span><small>مقاطع إيجابية فعلية ${m.test_positive_segments} · متوقعة ${m.predicted_positive_segments}</small></div>`).join('');$('multiLabelResults').innerHTML=`<h4>نتائج خط الأساس متعدد التسميات · نتائج استكشافية</h4><div class="metrics"><div class="metric"><span>Macro F1</span><strong>${d.macro_f1}</strong></div><div class="metric"><span>Micro F1</span><strong>${d.micro_f1}</strong></div><div class="metric"><span>Hamming Loss</span><strong>${d.hamming_loss}</strong></div><div class="metric"><span>Subset Accuracy</span><strong>${d.subset_accuracy}</strong></div><div class="metric"><span>التسجيلات · تدريب</span><strong>${d.train_recordings}</strong></div><div class="metric"><span>التسجيلات · اختبار</span><strong>${d.test_recordings}</strong></div></div>${rows}<p class="note">فحص التسرب: ${(d.train_source_hashes||[]).some(x=>(d.test_source_hashes||[]).includes(x))?'فشل':'لم يُكتشف تداخل في بصمات التسجيلات بين التدريب والاختبار'}.</p><ul>${(d.limitations||[]).map(x=>`<li>${safeText(x)}</li>`).join('')}</ul>`;$('multiLabelStatus').textContent='اكتمل التقييم الاستكشافي.';}catch(e){$('multiLabelStatus').textContent='تعذر التقييم: '+e.message;}finally{btn.disabled=false;}};
loadMultiInstrumentLabels();
refreshMultiInstrumentReadiness();


// V0.9.4 · optional local Demucs source separation.
async function refreshSeparationStatus(){
 const target=$('separationCapability');if(!target)return;
 try{
  const r=await fetch('/api/source-separation/status');const d=await r.json();if(!r.ok)throw new Error(d.detail||'Status unavailable');
  target.innerHTML=`<div class="history-row"><b>${d.demucs_available?'Demucs متوفر في بيئة التشغيل':'Demucs غير مثبت حالياً'}</b><span>النماذج: ${(d.supported_models||[]).map(name=>name+' '+(d.model_weights_cached?.[name]?'✓ checkpoint cached':'— checkpoint missing')).join(' · ')}</span><small>${safeText(d.install_hint||'')}</small><small>${safeText(d.method_note||'')}</small></div>`;
  if(!d.demucs_available)$('separationStatus').textContent='يمكن تثبيت المتطلب الاختياري بعد التحقق من توافق PyTorch وDemucs مع جهازك.';
 }catch(e){target.textContent='تعذر فحص Demucs: '+e.message;}
}
async function loadSeparationJobs(){
 const target=$('separationJobHistory');if(!target)return;
 try{
  const r=await fetch('/api/source-separation/jobs');const rows=await r.json();if(!r.ok)throw new Error(rows.detail||'Could not load jobs');
  const eligible=rows.filter(j=>j.status==='completed'&&Object.keys(j.stems||{}).length);['stemCompareJobA','stemCompareJobB'].forEach(id=>{const sel=$(id);if(sel){const previous=sel.value;sel.innerHTML='<option value="">اختر التسجيل</option>'+eligible.map(j=>`<option value="${safeText(j.job_id)}">${safeText(j.source_file_name)} · ${safeText(j.model_name)} · ${safeText(j.job_id.slice(0,8))}</option>`).join('');if(eligible.some(j=>j.job_id===previous))sel.value=previous;}});
  target.innerHTML=rows.length?'<h4>سجل عمليات فصل المصادر</h4><p class="note"><a class="export" href="/api/source-separation/stem-analyses.csv">تصدير تحاليل المسارات CSV</a></p>'+rows.map(job=>{
   const stems=Object.entries(job.stems||{}).map(([name,meta])=>`<a class="export" href="${safeText(meta.download_url)}" target="_blank" rel="noopener">${safeText(name)} · WAV</a>`).join(' ');
   const action=job.status==='completed'&&Object.keys(job.stems||{}).length?`<div class="compare-actions"><button class="secondary-btn analyze-separated-job" data-job="${safeText(job.job_id)}">تحليل المسارات المنفصلة</button></div><div class="history stem-analysis-results" id="stemAnalysis-${safeText(job.job_id)}"></div>`:'';
   return `<div class="history-row"><b>${safeText(job.source_file_name)} · ${safeText(job.model_name)} · ${safeText(job.status)}</b><span>${safeText(job.created_at)} · SHA-256 ${safeText(job.source_sha256.slice(0,16))}…</span><div>${stems||'لا توجد مسارات متاحة'}</div>${action}<small>${safeText(job.separation_note||'')}</small></div>`;
  }).join(''):'<p class="note">لا توجد عمليات فصل محفوظة بعد.</p>';
 }catch(e){target.textContent='تعذر تحميل سجل الفصل: '+e.message;}
}
if($('separationStatusBtn')){
 $('separationStatusBtn').onclick=refreshSeparationStatus;
 $('refreshSeparationJobsBtn').onclick=loadSeparationJobs;
 $('runSeparationBtn').onclick=async()=>{
  const file=$('separationAudioFile').files[0];if(!file){$('separationStatus').textContent='اختر ملفاً صوتياً أولاً.';return;}
  const btn=$('runSeparationBtn');btn.disabled=true;$('separationStatus').textContent='جارٍ تنفيذ الفصل محلياً. قد تستغرق العملية وقتاً حسب طول التسجيل والجهاز…';
  try{
   const fd=new FormData();fd.append('file',file);fd.append('model_name',$('separationModel').value);
   const r=await fetch('/api/source-separation/jobs',{method:'POST',body:fd});const d=await r.json();if(!r.ok)throw new Error(d.detail||'Separation failed');
   $('separationStatus').textContent=`اكتمل الفصل. تم إنشاء ${Object.keys(d.stems||{}).length} مساراً. راجعها قبل استخدامها في التدوين.`;
   await loadSeparationJobs();
  }catch(e){$('separationStatus').textContent='تعذر الفصل: '+e.message;await refreshSeparationStatus();}
  finally{btn.disabled=false;}
 };
 refreshSeparationStatus();loadSeparationJobs();
}


// V0.9.5 · analyze all generated stems and render compact per-stem metrics.
if($('separationJobHistory')){
 $('separationJobHistory').addEventListener('click',async ev=>{
  const btn=ev.target.closest('.analyze-separated-job');if(!btn)return;
  const job=btn.dataset.job,box=$(`stemAnalysis-${job}`);btn.disabled=true;btn.textContent='جارٍ تحليل المسارات…';
  try{
   const r=await fetch(`/api/source-separation/jobs/${job}/analyze`,{method:'POST'});const d=await r.json();if(!r.ok)throw new Error(d.detail||'Stem analysis failed');
   const rows=(d.stem_results||[]).map(x=>x.status==='analyzed'
    ?`<div class="history-row"><b>${safeText(x.stem_name)}</b><span>Duration ${x.duration_seconds}s · LUFS ${x.integrated_lufs??'—'} · RMS ${x.rms_dbfs??'—'} dBFS · Centroid ${x.spectral_centroid_hz??'—'} Hz</span><small>Specialized: ${(x.specialized_modules||[]).join(', ')||'general measurements only'} · ${safeText(JSON.stringify(x.specialized_summary||{}))} · SHA-256 ${safeText((x.stem_sha256||'').slice(0,16))}…</small></div>`
    :`<div class="history-row"><b>${safeText(x.stem_name)} · تعذّر التحليل</b><small>${safeText(x.error||'Unknown error')}</small></div>`).join('');
   box.innerHTML=`<h4>نتائج تحليل المسارات (${d.analyzed_count} ناجح / ${d.failed_count} فشل)</h4>${rows}<p class="note">${safeText(d.method_note||'')}</p>`;
   btn.textContent='إعادة تحليل المسارات';
  }catch(e){if(box)box.textContent='تعذر تحليل المسارات: '+e.message;btn.textContent='إعادة المحاولة';}
  finally{btn.disabled=false;}
 });
}

// V0.9.6 · compare saved analyses for matching estimated stems.
if($('compareStemJobsBtn')) $('compareStemJobsBtn').onclick=async()=>{
 const a=$('stemCompareJobA').value,b=$('stemCompareJobB').value,stem=$('stemCompareName').value,box=$('stemComparisonResults'),btn=$('compareStemJobsBtn');
 if(!a||!b||a===b){box.textContent='اختر تسجيلين مختلفين.';return;}
 btn.disabled=true;box.textContent='جارٍ تحميل المقارنة…';
 try{
  const qs=new URLSearchParams({job_a:a,job_b:b,stem_name:stem});const r=await fetch('/api/source-separation/compare?'+qs);const d=await r.json();if(!r.ok)throw new Error(d.detail||'Comparison failed');
  const rows=d.metrics.map(x=>`<tr><td>${safeText(x.metric)}</td><td>${x.job_a_value??'—'}</td><td>${x.job_b_value??'—'}</td><td>${x.difference_b_minus_a??'—'}</td></tr>`).join('');
  box.innerHTML=`<h4>نتائج مقارنة ${safeText(stem)}</h4><p><b>A:</b> ${safeText(d.job_a.source_file_name)} · ${safeText(d.job_a.model_name)} · ${safeText(d.job_a.duration_seconds)}s</p><p><b>B:</b> ${safeText(d.job_b.source_file_name)} · ${safeText(d.job_b.model_name)} · ${safeText(d.job_b.duration_seconds)}s</p><div class="table-wrap"><table><thead><tr><th>المقياس</th><th>A</th><th>B</th><th>B − A</th></tr></thead><tbody>${rows}</tbody></table></div><p class="note">${safeText(d.method_note)}</p><a class="export" href="/api/source-separation/comparison.csv?${qs.toString()}">تصدير المقارنة CSV</a><p class="note">بصمة المسار A: ${safeText(d.job_a.stem_sha256)}<br>بصمة المسار B: ${safeText(d.job_b.stem_sha256)}</p>`;
 }catch(e){box.textContent='تعذرت المقارنة: '+e.message;}finally{btn.disabled=false;}
};


// V0.9.9 · descriptive year-trend dashboard; experimental track stays separate.
let evolutionCache=null;
function renderEvolutionMetric(){
 const select=$('evolutionMetric'),box=$('evolutionResults');if(!select||!box||!evolutionCache)return;
 const key=select.value,item=evolutionCache.series[key];if(!item){box.innerHTML='<p class="note">لا توجد قياسات لهذا المقياس.</p>';return;}
 const rows=[...item.reference_points.map(x=>({...x,role:'reference'})),...item.experimental_points.map(x=>({...x,role:'experimental'}))].sort((a,b)=>a.year-b.year);
 const trend=item.trend;
 const trendText=trend?`<div class="metrics"><div class="metric"><span>Trend slope / year</span><strong>${Number(trend.slope_per_year).toFixed(5)}</strong></div><div class="metric"><span>Pearson r</span><strong>${trend.pearson_r===null?'—':Number(trend.pearson_r).toFixed(3)}</strong></div><div class="metric"><span>Reference observations</span><strong>${trend.n}</strong></div></div>`:'<p class="note">يتطلب تقدير الاتجاه ثلاث سنوات مرجعية مختلفة على الأقل مع قياسات فعلية.</p>';
 const table=rows.map(x=>`<tr><td>${x.year}</td><td>${safeText(x.title)}</td><td>${x.role==='reference'?'Reference':'Experimental'}</td><td>${Number(x.value).toFixed(5)}</td><td>#${x.analysis_id}</td></tr>`).join('');
 box.innerHTML=`<h4>${safeText(key)}</h4>${trendText}<div class="table-wrap"><table><thead><tr><th>Year</th><th>Track</th><th>Role</th><th>Measured value</th><th>Analysis ID</th></tr></thead><tbody>${table||'<tr><td colspan="5">لا توجد قياسات</td></tr>'}</tbody></table></div><p class="note">${(evolutionCache.method_notes||[]).map(safeText).join(' ')}</p>`;
}
if($('runEvolutionBtn'))$('runEvolutionBtn').onclick=async()=>{
 const btn=$('runEvolutionBtn'),box=$('evolutionResults');btn.disabled=true;box.textContent='جارٍ حساب الاتجاهات من القياسات المحفوظة…';
 try{
  const sets=await apiJson('/api/benchmarks');if(!sets.length)throw new Error('No benchmark set');const set=sets[0];
  evolutionCache=await apiJson(`/api/benchmarks/${set.benchmark_set.id}/evolution`);
  const select=$('evolutionMetric'),previous=select.value;select.innerHTML='';
  Object.keys(evolutionCache.series).sort().forEach(key=>{const o=document.createElement('option');o.value=key;o.textContent=key;select.append(o)});
  if(previous&&evolutionCache.series[previous])select.value=previous;
  if(!select.value&&select.options.length)select.selectedIndex=0;
  $('evolutionCsv').href=`/api/benchmarks/${set.benchmark_set.id}/evolution.csv`;$('evolutionCsv').setAttribute('aria-disabled','false');
  if(!select.options.length)box.textContent='لا توجد قياسات فعلية مرتبطة بالمجموعة بعد.';else renderEvolutionMetric();
 }catch(e){box.textContent='تعذر تحليل التطور: '+e.message;}finally{btn.disabled=false;}
};
if($('evolutionMetric'))$('evolutionMetric').addEventListener('change',renderEvolutionMetric);


// V1.0.0 · transparent benchmark completeness audit.
if($('runReadinessBtn'))$('runReadinessBtn').onclick=async()=>{
 const btn=$('runReadinessBtn'),box=$('readinessResults');btn.disabled=true;box.textContent='جارٍ فحص التغطية والتوثيق من البيانات المحفوظة…';
 try{
  const sets=await apiJson('/api/benchmarks');if(!sets.length)throw new Error('No benchmark set');
  const id=sets[0].benchmark_set.id,data=await apiJson(`/api/benchmarks/${id}/readiness`);
  $('readinessCsv').href=`/api/benchmarks/${id}/readiness.csv`;$('readinessCsv').setAttribute('aria-disabled','false');
  const status={checks_passed:'اجتازت الفحوصات المحددة',needs_documentation:'توجد نواقص توثيقية',incomplete:'المجموعة غير مكتملة'};
  const cards=(data.checks||[]).map(x=>`<div class="history-row"><b>${safeText(x.label)}</b><span>${safeText(x.status.toUpperCase())}</span><small>${safeText(x.detail)}</small></div>`).join('');
  const summary=data.summary||{};box.innerHTML=`<h4>${safeText(status[data.overall_status]||data.overall_status)}</h4><div class="metrics"><div class="metric"><span>الفحوصات الناجحة</span><strong>${summary.passed||0}/${summary.checks_total||0}</strong></div><div class="metric"><span>الأغاني المرتبطة</span><strong>${summary.tracks_linked||0}/${summary.tracks_total||0}</strong></div><div class="metric"><span>أنواع القياسات</span><strong>${summary.distinct_metrics||0}</strong></div></div><h4>قائمة الفحص</h4>${cards}<h4>حدود التقييم</h4><ul>${(data.limitations||[]).map(x=>`<li>${safeText(x)}</li>`).join('')}</ul>`;
 }catch(e){box.textContent='تعذّر فحص الجاهزية: '+e.message;}finally{btn.disabled=false;}
};


// V1.1.0 · YouTube Studio CSV snapshots and descriptive audio-performance associations.
const youtubeCsvInput=$('youtubeCsvFile');
if(youtubeCsvInput) youtubeCsvInput.addEventListener('change',()=>{
 const f=youtubeCsvInput.files[0];$('youtubeCsvName').textContent=f?`${f.name} · ${(f.size/1024).toFixed(1)} KB`:'اختر ملف CSV';$('importYoutubeCsvBtn').disabled=!f;
});
if($('importYoutubeCsvBtn')) $('importYoutubeCsvBtn').onclick=async()=>{
 const f=$('youtubeCsvFile').files[0];if(!f)return;const btn=$('importYoutubeCsvBtn');btn.disabled=true;$('youtubeStatus').textContent='جارٍ استيراد ملف YouTube Studio…';
 try{const form=new FormData();form.append('file',f);const r=await fetch('/api/youtube/import-csv',{method:'POST',body:form});const d=await r.json();if(!r.ok)throw new Error(d.detail||'Import failed');$('youtubeStatus').textContent=`تم استيراد ${d.imported} سجل/سجلات. المصدر: ${d.source_file_name}`;await loadYoutubeTrackGuide();}
 catch(e){$('youtubeStatus').textContent='تعذر الاستيراد: '+e.message;}finally{btn.disabled=false;}
};
async function loadYoutubeTrackGuide(){
 try{const sets=await apiJson('/api/benchmarks');const tracks=sets.flatMap(x=>x.tracks||[]);$('youtubeTrackGuide').innerHTML='<h4>معرّفات الأغاني لعمود benchmark_track_id</h4>'+tracks.map(t=>`<div class="history-row"><b>#${t.id} · ${t.year} · ${safeText(t.title)}</b><span>${t.linked_analysis_id?'Audio linked':'Audio not linked'}</span></div>`).join('');}catch(e){$('youtubeTrackGuide').textContent='تعذر تحميل قائمة الأغاني: '+e.message;}
}
if($('runYoutubeReportBtn'))$('runYoutubeReportBtn').onclick=async()=>{
 const btn=$('runYoutubeReportBtn'),box=$('youtubeResults');btn.disabled=true;box.textContent='جارٍ إعداد المقارنة من snapshots المحفوظة…';
 try{const sets=await apiJson('/api/benchmarks');if(!sets.length)throw new Error('No benchmark set');const id=sets[0].benchmark_set.id,d=await apiJson(`/api/youtube/benchmarks/${id}/report`);$('youtubeReportCsv').href=`/api/youtube/benchmarks/${id}/report.csv`;$('youtubeReportCsv').setAttribute('aria-disabled','false');
 const cards=d.tracks.map(t=>{const s=t.youtube_snapshot||{};return `<div class="history-row"><b>${t.year} · ${safeText(t.title)}</b><span>${t.video_linked?'YouTube linked':'No YouTube snapshot'} · ${t.analysis_available?'Audio linked':'No audio analysis'}</span>${t.video_linked?`<small>Views: ${s.views??'—'} · Impressions: ${s.impressions??'—'} · CTR: ${s.impressions_ctr_pct??'—'}% · Watch time: ${s.watch_time_hours??'—'} h · Avg view duration: ${s.average_view_duration_seconds??'—'} s · Snapshot: ${safeText(s.snapshot_date)}</small>`:''}</div>`}).join('');
 const corr=d.associations.map(a=>`<tr><td>${safeText(a.audio_metric)}</td><td>${safeText(a.youtube_metric)}</td><td>${a.n}</td><td>${a.pearson_r===null?'—':Number(a.pearson_r).toFixed(3)}</td><td>${safeText(a.status)}</td></tr>`).join('');
 box.innerHTML=`<div class="metrics"><div class="metric"><span>Linked videos</span><strong>${d.summary.videos_linked}/${d.summary.tracks_total}</strong></div><div class="metric"><span>Audio + YouTube pairs</span><strong>${d.summary.tracks_with_audio_and_youtube}</strong></div></div><h4>أحدث Snapshot لكل فيديو</h4>${cards}<h4>الارتباط الوصفي بين القياسات الصوتية والمشاهدات</h4><div class="table-wrap"><table><thead><tr><th>Audio metric</th><th>YouTube metric</th><th>N</th><th>Pearson r</th><th>Status</th></tr></thead><tbody>${corr||'<tr><td colspan="5">لا توجد أزواج كافية للتحليل بعد.</td></tr>'}</tbody></table></div><ul>${d.method_notes.map(x=>`<li>${safeText(x)}</li>`).join('')}</ul>`;
 }catch(e){box.textContent='تعذر إنشاء التقرير: '+e.message;}finally{btn.disabled=false;}
};
if($('youtubeTrackGuide'))loadYoutubeTrackGuide();


// V1.2.0 · Paid campaign data remain separate from YouTube Studio snapshots.
const adsFile=$('youtubeAdsCsvFile');
if(adsFile)adsFile.addEventListener('change',()=>{const f=adsFile.files[0];$('youtubeAdsCsvName').textContent=f?`${f.name} · ${(f.size/1024).toFixed(1)} KB`:'اختر ملف Google Ads CSV';$('importYoutubeAdsCsvBtn').disabled=!f;});
async function loadYoutubeAdCampaigns(selected=''){
 const campaigns=await apiJson('/api/youtube-ads/campaigns');
 $('youtubeAdsCampaignSelect').innerHTML=campaigns.map(c=>`<option value="${safeText(c.campaign_id)}">${safeText(c.campaign_name)} · ${safeText(c.campaign_id)} · ${c.daily_rows} days</option>`).join('')||'<option value="">لا توجد حملات مستوردة</option>';
 if(selected)$('youtubeAdsCampaignSelect').value=selected;
 const id=$('youtubeAdsCampaignSelect').value;$('youtubeAdsDailyCsv').href=id?`/api/youtube-ads/campaigns/${encodeURIComponent(id)}/daily.csv`:'#';$('youtubeAdsDailyCsv').setAttribute('aria-disabled',id?'false':'true');
}
if($('youtubeAdsCampaignSelect'))$('youtubeAdsCampaignSelect').addEventListener('change',()=>loadYoutubeAdCampaigns($('youtubeAdsCampaignSelect').value));
if($('importYoutubeAdsCsvBtn'))$('importYoutubeAdsCsvBtn').onclick=async()=>{
 const f=$('youtubeAdsCsvFile').files[0];if(!f)return;const btn=$('importYoutubeAdsCsvBtn');btn.disabled=true;$('youtubeAdsStatus').textContent='جارٍ استيراد بيانات الحملة المدفوعة…';
 try{const form=new FormData();form.append('file',f);const r=await fetch('/api/youtube-ads/import-csv',{method:'POST',body:form});const d=await r.json();if(!r.ok)throw new Error(d.detail||'Import failed');$('youtubeAdsStatus').textContent=`تم استيراد ${d.imported} سجلاً. الحملات: ${d.campaign_ids.join(', ')}`;await loadYoutubeAdCampaigns(d.campaign_ids[0]||'');}
 catch(e){$('youtubeAdsStatus').textContent='تعذر الاستيراد: '+e.message;}finally{btn.disabled=false;}
};
if($('runYoutubeAdsReportBtn'))$('runYoutubeAdsReportBtn').onclick=async()=>{
 const campaign=$('youtubeAdsCampaignSelect').value,box=$('youtubeAdsResults'),btn=$('runYoutubeAdsReportBtn');if(!campaign){$('youtubeAdsStatus').textContent='استورد ملف حملة أولاً.';return;}btn.disabled=true;box.textContent='جارٍ حساب مؤشرات مراحل الحملة…';
 const phase=(a,b)=>({start_date:$(a).value,end_date:$(b).value});
 try{const phases={pre:phase('adsPreStart','adsPreEnd'),during:phase('adsDuringStart','adsDuringEnd'),post:phase('adsPostStart','adsPostEnd')};for(const [k,v] of Object.entries(phases))if(!v.start_date||!v.end_date)delete phases[k];
 const d=await apiJson(`/api/youtube-ads/campaigns/${encodeURIComponent(campaign)}/phase-report`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({phases})});
 const cards=Object.entries(d.phases).map(([name,p])=>`<div class="history-row"><b>${name.toUpperCase()} · ${p.start_date} – ${p.end_date}</b><span>${p.days_with_data} أيام ببيانات</span><small>Impressions: ${p.impressions} · Clicks: ${p.clicks} · Video views: ${p.video_views} · Cost: ${p.cost??'—'} ${p.currency_code||''} · CTR: ${p.ctr_pct===null?'—':p.ctr_pct.toFixed(2)+'%'} · CPV: ${p.cpv===null?'—':p.cpv.toFixed(4)} · CPC: ${p.cpc===null?'—':p.cpc.toFixed(4)}<br>${(p.notes||[]).map(safeText).join(' ')}</small></div>`).join('');
 const changes=d.comparisons.map(c=>`<h4>${c.comparison}</h4><div class="table-wrap"><table><thead><tr><th>Metric</th><th>Absolute change</th><th>Change %</th></tr></thead><tbody>${Object.entries(c.changes).map(([m,v])=>`<tr><td>${safeText(m)}</td><td>${v.absolute_change===null?'—':Number(v.absolute_change).toFixed(3)}</td><td>${v.percent_change===null?'—':Number(v.percent_change).toFixed(2)+'%'}</td></tr>`).join('')}</tbody></table></div>`).join('');
 box.innerHTML=`<div class="metrics"><div class="metric"><span>Imported daily rows</span><strong>${d.coverage.imported_daily_rows}</strong></div><div class="metric"><span>Campaign</span><strong>${safeText(d.campaign_name)}</strong></div></div><h4>مؤشرات كل مرحلة</h4>${cards}${changes}<ul>${d.method_notes.map(x=>`<li>${safeText(x)}</li>`).join('')}</ul>`;
 }catch(e){box.textContent='تعذر إنشاء التقرير: '+e.message;}finally{btn.disabled=false;}
};
if($('youtubeAdsCampaignSelect'))loadYoutubeAdCampaigns().catch(e=>$('youtubeAdsStatus').textContent='تعذر تحميل الحملات: '+e.message);

// V1.3.0 · Explicit traffic-source paid/non-paid comparison.
const trafficFile=$('youtubeTrafficCsvFile');
if(trafficFile)trafficFile.addEventListener('change',()=>{const f=trafficFile.files[0];$('youtubeTrafficCsvName').textContent=f?`${f.name} · ${(f.size/1024).toFixed(1)} KB`:'اختر YouTube Studio Traffic-source CSV';$('importYoutubeTrafficCsvBtn').disabled=!f;});
async function loadYoutubeImpactSelectors(){
 const [videos,campaigns]=await Promise.all([apiJson('/api/youtube-impact/videos'),apiJson('/api/youtube-ads/campaigns')]);
 $('youtubeImpactVideoSelect').innerHTML=videos.map(v=>`<option value="${safeText(v.video_id)}">${safeText(v.video_id)} · ${v.daily_source_rows} rows · ${safeText(v.first_date)}–${safeText(v.last_date)}</option>`).join('')||'<option value="">لا توجد فيديوهات مستوردة</option>';
 $('youtubeImpactCampaignSelect').innerHTML=campaigns.map(c=>`<option value="${safeText(c.campaign_id)}">${safeText(c.campaign_name)} · ${safeText(c.campaign_id)}</option>`).join('')||'<option value="">لا توجد حملات</option>';
 const id=$('youtubeImpactVideoSelect').value;$('youtubeTrafficExport').href=id?`/api/youtube-impact/traffic.csv?video_id=${encodeURIComponent(id)}`:'#';$('youtubeTrafficExport').setAttribute('aria-disabled',id?'false':'true');
}
if($('youtubeImpactVideoSelect'))$('youtubeImpactVideoSelect').addEventListener('change',()=>{const id=$('youtubeImpactVideoSelect').value;$('youtubeTrafficExport').href=id?`/api/youtube-impact/traffic.csv?video_id=${encodeURIComponent(id)}`:'#';$('youtubeTrafficExport').setAttribute('aria-disabled',id?'false':'true');});
if($('importYoutubeTrafficCsvBtn'))$('importYoutubeTrafficCsvBtn').onclick=async()=>{
 const f=$('youtubeTrafficCsvFile').files[0];if(!f)return;const btn=$('importYoutubeTrafficCsvBtn');btn.disabled=true;$('youtubeImpactStatus').textContent='جارٍ استيراد بيانات مصادر الزيارات…';
 try{const form=new FormData();form.append('file',f);const r=await fetch('/api/youtube-impact/import-traffic-csv',{method:'POST',body:form});const d=await r.json();if(!r.ok)throw new Error(d.detail||'Import failed');$('youtubeImpactStatus').textContent=`تم استيراد ${d.imported} سجلاً. Paid: ${d.classification_counts.paid_advertising} · Non-paid: ${d.classification_counts.organic_youtube + d.classification_counts.non_paid_other} · Unknown: ${d.classification_counts.unknown}. ${d.note}`;await loadYoutubeImpactSelectors();if(d.video_ids.length)$('youtubeImpactVideoSelect').value=d.video_ids[0];$('youtubeImpactVideoSelect').dispatchEvent(new Event('change'));}
 catch(e){$('youtubeImpactStatus').textContent='تعذر الاستيراد: '+e.message;}finally{btn.disabled=false;}
};
if($('runYoutubeImpactBtn'))$('runYoutubeImpactBtn').onclick=async()=>{
 const video_id=$('youtubeImpactVideoSelect').value,campaign_id=$('youtubeImpactCampaignSelect').value,start_date=$('impactStartDate').value,end_date=$('impactEndDate').value,box=$('youtubeImpactResults'),btn=$('runYoutubeImpactBtn');
 if(!video_id||!campaign_id||!start_date||!end_date){$('youtubeImpactStatus').textContent='اختر الفيديو والحملة وحدد بداية الفترة ونهايتها.';return;}
 btn.disabled=true;box.textContent='جارٍ تحليل مصادر الزيارات ومقارنتها ببيانات الحملة…';
 try{const d=await apiJson('/api/youtube-impact/report',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({video_id,campaign_id,start_date,end_date})});
 const fmt=v=>v===null||v===undefined?'—':Number(v).toLocaleString(undefined,{maximumFractionDigits:2});
 const names={paid_advertising:'مصادر إعلانية مدفوعة',organic_youtube:'مصادر YouTube العضوية المعروفة',non_paid_other:'مصادر أخرى غير مدفوعة',unknown:'مصادر غير معروفة'};
 const cards=Object.entries(d.traffic_sources).filter(([k])=>['paid_advertising','organic_youtube','non_paid_other','unknown'].includes(k)).map(([k,v])=>`<div class="history-row"><b>${names[k]}</b><span>${v.rows} rows</span><small>Views: ${fmt(v.views)} · Watch time: ${fmt(v.watch_time_hours)} h · Avg duration: ${fmt(v.average_view_duration_seconds)} s · Subscribers gained: ${fmt(v.subscribers_gained)}<br>Sources: ${v.traffic_sources.map(safeText).join(', ')||'—'}</small></div>`).join('');
 const g=d.google_ads,t=d.traffic_sources;
 box.innerHTML=`<div class="metrics"><div class="metric"><span>YouTube organic-source views</span><strong>${fmt(t.organic_youtube.views)}</strong></div><div class="metric"><span>Paid source views (Studio)</span><strong>${fmt(t.paid_advertising.views)}</strong></div><div class="metric"><span>Google Ads video views</span><strong>${fmt(g.video_views)}</strong></div><div class="metric"><span>YouTube organic-source watch time</span><strong>${fmt(t.organic_youtube.watch_time_hours)} h</strong></div></div><h4>Traffic-source breakdown · ${safeText(d.period.start_date)} – ${safeText(d.period.end_date)}</h4>${cards}<h4>Google Ads campaign (separate platform report)</h4><div class="history-row"><b>${safeText(d.campaign_name||d.campaign_id)}</b><small>Impressions: ${fmt(g.impressions)} · Clicks: ${fmt(g.clicks)} · Video views: ${fmt(g.video_views)} · Cost: ${fmt(g.cost)} ${safeText(g.currency_code||'')} · CPV: ${fmt(g.cpv)} · CPC: ${fmt(g.cpc)}</small></div><h4>Data coverage</h4><p>Traffic rows: ${d.coverage.traffic_source_rows} · Paid campaign rows: ${d.coverage.paid_campaign_rows} · Unknown-source rows: ${d.coverage.unknown_source_rows}</p><ul>${d.method_notes.map(x=>`<li>${safeText(x)}</li>`).join('')}</ul>`;
 $('youtubeImpactStatus').textContent='اكتمل التقرير. راجع تصنيف مصادر YouTube العضوية قبل اعتماد النتائج.';
 }catch(e){box.textContent='تعذر إنشاء التقرير: '+e.message;}finally{btn.disabled=false;}
};
if($('youtubeImpactVideoSelect'))loadYoutubeImpactSelectors().catch(e=>$('youtubeImpactStatus').textContent='تعذر تحميل الفيديوهات والحملات: '+e.message);

// V1.4.0 · Audience-retention curve research (researcher-supplied points).
const retentionFile=$('youtubeRetentionCsvFile');
if(retentionFile)retentionFile.addEventListener('change',()=>{const f=retentionFile.files[0];$('youtubeRetentionCsvName').textContent=f?`${f.name} · ${(f.size/1024).toFixed(1)} KB`:'اختر Audience Retention CSV';$('importYoutubeRetentionCsvBtn').disabled=!f;});
async function loadYoutubeRetentionSelectors(selectedVideo='',selectedSample=''){
 const items=await apiJson('/api/youtube-retention/videos');
 const groups=new Map();for(const x of items){if(!groups.has(x.video_id))groups.set(x.video_id,[]);groups.get(x.video_id).push(x);}
 $('youtubeRetentionVideoSelect').innerHTML=[...groups.keys()].map(v=>`<option value="${safeText(v)}">${safeText(v)} · ${groups.get(v).reduce((a,x)=>a+x.point_count,0)} points</option>`).join('')||'<option value="">لا توجد منحنيات مستوردة</option>';
 if(selectedVideo&&groups.has(selectedVideo))$('youtubeRetentionVideoSelect').value=selectedVideo;
 const vid=$('youtubeRetentionVideoSelect').value, samples=groups.get(vid)||[];
 $('youtubeRetentionSampleSelect').innerHTML=samples.map(x=>`<option value="${safeText(x.sample_type)}">${safeText(x.sample_type||'Default sample')} · ${x.point_count} points</option>`).join('')||'<option value="">Default sample</option>';
 if(selectedSample&&samples.some(x=>x.sample_type===selectedSample))$('youtubeRetentionSampleSelect').value=selectedSample;
 const sample=$('youtubeRetentionSampleSelect').value;
 const url=vid?`/api/youtube-retention/points.csv?video_id=${encodeURIComponent(vid)}&sample_type=${encodeURIComponent(sample)}`:'#';
 $('youtubeRetentionCsvExport').href=url;$('youtubeRetentionCsvExport').setAttribute('aria-disabled',vid?'false':'true');
}
if($('youtubeRetentionVideoSelect'))$('youtubeRetentionVideoSelect').addEventListener('change',()=>loadYoutubeRetentionSelectors().catch(e=>$('youtubeRetentionStatus').textContent=e.message));
if($('youtubeRetentionSampleSelect'))$('youtubeRetentionSampleSelect').addEventListener('change',()=>loadYoutubeRetentionSelectors($('youtubeRetentionVideoSelect').value,$('youtubeRetentionSampleSelect').value).catch(e=>$('youtubeRetentionStatus').textContent=e.message));
if($('importYoutubeRetentionCsvBtn'))$('importYoutubeRetentionCsvBtn').addEventListener('click',async()=>{
 const f=$('youtubeRetentionCsvFile').files[0];if(!f)return;const btn=$('importYoutubeRetentionCsvBtn');btn.disabled=true;$('youtubeRetentionStatus').textContent='جارٍ استيراد نقاط منحنى الاحتفاظ…';
 try{const form=new FormData();form.append('file',f);const r=await fetch('/api/youtube-retention/import-csv',{method:'POST',body:form});const d=await r.json();if(!r.ok)throw new Error(d.detail||'Import failed');$('youtubeRetentionStatus').textContent=`تم استيراد ${d.imported} نقطة من ${d.video_ids.length} فيديو. ${d.note}`;await loadYoutubeRetentionSelectors(d.video_ids[0]||'',d.sample_types[0]||'');}
 catch(e){$('youtubeRetentionStatus').textContent='تعذر الاستيراد: '+e.message;}finally{btn.disabled=false;}
});
if($('runYoutubeRetentionBtn'))$('runYoutubeRetentionBtn').addEventListener('click',async()=>{
 const video=$('youtubeRetentionVideoSelect').value,sample=$('youtubeRetentionSampleSelect').value,box=$('youtubeRetentionResults'),btn=$('runYoutubeRetentionBtn');if(!video){$('youtubeRetentionStatus').textContent='استورد منحنى احتفاظ أولاً.';return;}btn.disabled=true;box.textContent='جارٍ تحليل نقاط منحنى الاحتفاظ…';
 try{const d=await apiJson(`/api/youtube-retention/report?video_id=${encodeURIComponent(video)}&sample_type=${encodeURIComponent(sample)}`),a=d.analysis,fmtv=x=>x===null||x===undefined?'—':Number(x).toFixed(2);
 const pts=a.points,w=760,h=230,pad=34,minT=pts[0].video_time_seconds,maxT=pts[pts.length-1].video_time_seconds;
 const xy=pts.map(x=>`${pad+(x.video_time_seconds-minT)/(maxT-minT||1)*(w-pad*2)},${h-pad-(x.retention_pct/100)*(h-pad*2)}`).join(' ');
 const drops=a.large_drop_events.map(x=>`<div class="history-row"><b>Drop: −${fmtv(Math.abs(x.change_pp))} pp</b><small>${fmtv(x.from_seconds)}s → ${fmtv(x.to_seconds)}s</small></div>`).join('')||'<p>لا توجد هبوطات تتجاوز العتبة الوصفية (5 نقاط مئوية).</p>';
 const rises=a.large_rise_events.map(x=>`<div class="history-row"><b>Rise: +${fmtv(x.change_pp)} pp</b><small>${fmtv(x.from_seconds)}s → ${fmtv(x.to_seconds)}s</small></div>`).join('')||'<p>لا توجد ارتفاعات تتجاوز العتبة الوصفية (5 نقاط مئوية).</p>';
 const segments=a.segment_summary.map(x=>`<div class="history-row"><b>${safeText(x.segment_label)}</b><small>${x.points} points · Mean ${fmtv(x.mean_retention_pct)}% · Range ${fmtv(x.min_retention_pct)}–${fmtv(x.max_retention_pct)}%</small></div>`).join('');
 box.innerHTML=`<div class="metrics"><div class="metric"><span>Start retention</span><strong>${fmtv(a.start_retention_pct)}%</strong></div><div class="metric"><span>End retention</span><strong>${fmtv(a.end_retention_pct)}%</strong></div><div class="metric"><span>Time-weighted mean</span><strong>${fmtv(a.time_weighted_mean_retention_pct)}%</strong></div><div class="metric"><span>Net change</span><strong>${fmtv(a.net_change_pp)} pp</strong></div></div><h4>Audience retention curve · ${safeText(video)}</h4><div class="table-wrap"><svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Audience retention curve" style="width:100%;max-width:760px;height:auto;background:var(--panel, #101820);border-radius:10px"><line x1="${pad}" y1="${pad}" x2="${pad}" y2="${h-pad}" stroke="currentColor" opacity=".35"/><line x1="${pad}" y1="${h-pad}" x2="${w-pad}" y2="${h-pad}" stroke="currentColor" opacity=".35"/><polyline fill="none" stroke="var(--accent,#4da3ff)" stroke-width="3" points="${xy}"/>${pts.map(x=>`<circle cx="${pad+(x.video_time_seconds-minT)/(maxT-minT||1)*(w-pad*2)}" cy="${h-pad-(x.retention_pct/100)*(h-pad*2)}" r="3" fill="var(--accent,#4da3ff)"/>`).join('')}<text x="${pad}" y="20" fill="currentColor" font-size="12">100%</text><text x="${pad}" y="${h-pad+18}" fill="currentColor" font-size="12">0%</text></svg></div><p>Points: ${a.point_count} · Coverage: ${fmtv(a.duration_covered_seconds)} seconds · Slope: ${fmtv(a.slope_pp_per_minute)} pp/min</p><h4>Large local drops</h4>${drops}<h4>Large local rises (possible replay-interest signal, not proof)</h4>${rises}<h4>Researcher-labelled music sections</h4>${segments||'<p>No segment labels supplied.</p>'}<h4>Methodological notes</h4><ul>${a.method_notes.map(x=>`<li>${safeText(x)}</li>`).join('')}</ul>`;
 $('youtubeRetentionStatus').textContent='اكتمل التحليل الوصفي. تحقق من مصدر النقاط وتعريف المقياس قبل الاستشهاد بالنتائج.';
 }catch(e){box.textContent='تعذر التحليل: '+e.message;}finally{btn.disabled=false;}
});
if($('youtubeRetentionVideoSelect'))loadYoutubeRetentionSelectors().catch(e=>$('youtubeRetentionStatus').textContent='تعذر تحميل منحنيات الاحتفاظ: '+e.message);


// V1.5.0 · Align researcher-labelled music sections with audience-retention curves.
const musicSectionsFile=$('youtubeMusicSectionsCsvFile');
if(musicSectionsFile)musicSectionsFile.addEventListener('change',()=>{const f=musicSectionsFile.files[0];$('youtubeMusicSectionsCsvName').textContent=f?`${f.name} · ${(f.size/1024).toFixed(1)} KB`:'اختر خريطة المقاطع الموسيقية CSV';$('importYoutubeMusicSectionsBtn').disabled=!f;});
if($('importYoutubeMusicSectionsBtn'))$('importYoutubeMusicSectionsBtn').addEventListener('click',async()=>{
 const f=musicSectionsFile.files[0];if(!f)return;const btn=$('importYoutubeMusicSectionsBtn');btn.disabled=true;$('youtubeStructureRetentionStatus').textContent='جارٍ استيراد خريطة المقاطع…';
 try{const form=new FormData();form.append('file',f);const r=await fetch('/api/youtube-structure-retention/import-csv',{method:'POST',body:form});const d=await r.json();if(!r.ok)throw new Error(d.detail||'Import failed');$('youtubeStructureRetentionStatus').textContent=`تم استيراد ${d.imported} مقطعاً من ${d.video_ids.length} فيديو. ${d.note}`;}
 catch(e){$('youtubeStructureRetentionStatus').textContent='تعذر الاستيراد: '+e.message;}finally{btn.disabled=false;}
});
if($('runYoutubeStructureRetentionBtn'))$('runYoutubeStructureRetentionBtn').addEventListener('click',async()=>{
 const video=$('youtubeRetentionVideoSelect')?.value||'',sample=$('youtubeRetentionSampleSelect')?.value||'',box=$('youtubeStructureRetentionResults'),btn=$('runYoutubeStructureRetentionBtn');if(!video){$('youtubeStructureRetentionStatus').textContent='استورد منحنى الاحتفاظ أولاً واختر الفيديو.';return;}btn.disabled=true;box.textContent='جارٍ ربط المقاطع بمنحنى الاحتفاظ…';
 try{const d=await apiJson(`/api/youtube-structure-retention/report?video_id=${encodeURIComponent(video)}&sample_type=${encodeURIComponent(sample)}`),a=d.analysis,fmt=x=>x===null||x===undefined?'—':Number(x).toFixed(2);
 const sections=a.sections.map(x=>`<div class="history-row"><b>${safeText(x.section_label)} · ${safeText(x.status)}</b><small>${fmt(x.start_seconds)}–${fmt(x.end_seconds)}s · Mean retention ${fmt(x.mean_retention_pct)}% · Change ${fmt(x.retention_change_pp)} pp · ${x.retention_points||0} supplied points</small></div>`).join('');
 const corrs=Object.entries(a.feature_retention_correlations).map(([k,v])=>`<div class="history-row"><b>${safeText(k)}</b><small>Pearson r: ${fmt(v.pearson_r)} · Matched sections: ${v.paired_sections} · ${safeText(v.status)}</small></div>`).join('');
 box.innerHTML=`<div class="metrics"><div class="metric"><span>Musical sections</span><strong>${a.section_count}</strong></div><div class="metric"><span>Aligned sections</span><strong>${a.aligned_section_count}</strong></div><div class="metric"><span>Outside coverage</span><strong>${a.outside_coverage_count}</strong></div></div><h4>Section-level retention · ${safeText(video)}</h4>${sections}<h4>Audio feature × retention correlations</h4>${corrs}<h4>Methodological notes</h4><ul>${a.method_notes.map(x=>`<li>${safeText(x)}</li>`).join('')}</ul>`;
 const url=`/api/youtube-structure-retention/sections.csv?video_id=${encodeURIComponent(video)}&sample_type=${encodeURIComponent(sample)}`;$('youtubeMusicSectionsExport').href=url;$('youtubeMusicSectionsExport').setAttribute('aria-disabled','false');$('youtubeStructureRetentionStatus').textContent='اكتمل الربط الزمني الوصفي. افحص التغطية ومصدر القياسات قبل الاستشهاد.';
 }catch(e){box.textContent='تعذر التحليل: '+e.message;$('youtubeStructureRetentionStatus').textContent=e.message;}finally{btn.disabled=false;}
});

if($('resolveAudioYoutubeBtn')){
 $('resolveAudioYoutubeBtn').addEventListener('click',async()=>{
  const button=$('resolveAudioYoutubeBtn'),status=$('audioYoutubeStatus'),box=$('audioYoutubeMetadata'),url=$('audioYoutubeUrl').value.trim();
  if(!url){status.textContent=lang.value==='ar'?'ألصق رابط YouTube أولاً.':'Paste a YouTube link first.';return;}
  button.disabled=true;status.textContent=lang.value==='ar'?'جارٍ استخراج البيانات العامة…':'Fetching public video metadata…';box.innerHTML='';
  try{
   const data=await apiJson('/api/youtube/resolve',{method:'POST',body:JSON.stringify({url:url})});
   $('audioYoutubeUrl').value=data.url||url;
   const fields=[['العنوان / Title',data.title],['الفنان أو القناة / Artist or channel',data.artist||data.channel],['السنة / Year',data.year],['المدة / Duration',data.duration_seconds],['مصدر البيانات / Source',data.metadata_source]];
   fields.forEach(([label,value])=>{const row=document.createElement('div');row.className='history-row';const a=document.createElement('b');a.textContent=label;const b=document.createElement('span');b.textContent=value===null||value===undefined||value===''?'—':String(value);row.append(a,b);box.append(row);});
   if(data.thumbnail_url){const image=document.createElement('img');image.src=data.thumbnail_url;image.alt='YouTube thumbnail';image.loading='lazy';image.style.maxWidth='160px';image.style.borderRadius='8px';box.append(image);}
   if($('stage28Title'))$('stage28Title').value=data.title||'';
   if($('stage28Artist'))$('stage28Artist').value=data.artist||data.channel||'';
   if($('stage28Year')&&data.year)$('stage28Year').value=data.year;
   if($('stage28YoutubeUrl'))$('stage28YoutubeUrl').value=data.url||url;
   status.textContent=data.needs_manual_review?'استُخرجت البيانات المتاحة؛ راجع السنة أو الحقول الناقصة يدوياً.':'اكتمل استخراج البيانات. راجع المعلومات قبل اعتمادها.';
  }catch(error){status.textContent='تعذّر استخراج البيانات: '+error.message;}
  finally{button.disabled=false;}
 });
}


/* TNMAA subscription catalogue preview — display only; no checkout or entitlement activation. */
(()=>{
 const currency=$('pricingCurrency'),period=$('pricingPeriod');
 if(!currency||!period)return;
 const copy={
  ar:{title:'خطط الاشتراك',subtitle:'أسعار مقترحة معروضة بوضوح؛ الدفع سيكون متاحاً قريباً.',status:'الدفع: قريباً',currency:'العملة',period:'دورية الاشتراك',free:'مجانية',trialDuration:'7 أيام تجريبية',trial1:'3 تحاليل صوتية خلال الفترة التجريبية',trial2:'مؤشرات LUFS وRMS وTrue Peak وLRA',trial3:'مقارنة مرجعية واحدة وتقرير تجريبي',academic:'أكاديمية',student1:'30 تحليلاً في دورة الفوترة',student2:'مقارنة الأغاني وإعداد التقارير البحثية',student3:'تصدير PDF وCSV',student4:'التحقق من صفة الطالب مطلوب',pro:'للمحترفين',pro1:'120 تحليلاً في دورة الفوترة',pro2:'مقارنة دفعات من الأغاني بمرجع واحد',pro3:'تقارير تقنية متقدمة وسجل المشاريع',pro4:'تصدير النتائج والبيانات',unavailable:'قريباً',disclaimer:'تنبيه: الأسعار والحصص أعلاه نموذج معتمد للتخطيط فقط. الحصص لم تُفعّل تقنياً بعد، ولا توجد حالياً حسابات مدفوعة أو معالجة مدفوعات. لن يتم تحصيل أي مبلغ من هذه الصفحة.',monthly:'/ شهرياً',annual:'/ سنوياً · دفع مقدّم'},
  fr:{title:'Formules d’abonnement',subtitle:'Tarifs proposés à titre indicatif ; paiement bientôt disponible.',status:'Paiement : bientôt disponible',currency:'Devise',period:'Périodicité',free:'Gratuit',trialDuration:'Essai de 7 jours',trial1:'3 analyses audio pendant l’essai',trial2:'Mesures LUFS, RMS, True Peak et LRA',trial3:'Une comparaison de référence et un rapport exemple',academic:'Académique',student1:'30 analyses par période de facturation',student2:'Comparaison de morceaux et rapports de recherche',student3:'Export PDF et CSV',student4:'Vérification du statut étudiant requise',pro:'Professionnels',pro1:'120 analyses par période de facturation',pro2:'Comparaison par lots avec une référence',pro3:'Rapports techniques avancés et historique des projets',pro4:'Export des résultats et données',unavailable:'Bientôt disponible',disclaimer:'Note : ces prix et quotas sont un modèle de planification approuvé. Les quotas ne sont pas encore appliqués ; aucun compte payant ni paiement réel n’est actif. Aucun montant ne sera prélevé ici.',monthly:'/ mois',annual:'/ an · paiement anticipé'},
  en:{title:'Subscription plans',subtitle:'Proposed display prices; payments will be available soon.',status:'Payments: coming soon',currency:'Currency',period:'Billing interval',free:'Free',trialDuration:'7-day trial',trial1:'3 audio analyses during the trial',trial2:'LUFS, RMS, True Peak and LRA metrics',trial3:'One reference comparison and sample report',academic:'Academic',student1:'30 analyses per billing period',student2:'Track comparison and research reports',student3:'PDF and CSV export',student4:'Student status verification required',pro:'For professionals',pro1:'120 analyses per billing period',pro2:'Batch comparison against one reference',pro3:'Advanced technical reports and project history',pro4:'Export results and data',unavailable:'Coming soon',disclaimer:'Note: these prices and quotas are an approved planning model only. Quotas are not yet enforced; no paid accounts or payment processing are active. This page will not charge you.',monthly:'/ month',annual:'/ year · paid upfront'}
 };
 const price={trial:{USD:{monthly:0,annual:0},EUR:{monthly:0,annual:0}},student:{USD:{monthly:4.99,annual:49.99},EUR:{monthly:4.49,annual:44.99}},professional:{USD:{monthly:15.99,annual:159.99},EUR:{monthly:14.99,annual:149.99}}};
 const fmt=(n,c,l)=>n===0?(l==='ar'?'مجاني':l==='fr'?'Gratuit':'Free'):(c==='USD'?'
 function render(){
  const t=copy[lang?.value||'ar']||copy.ar, c=currency.value, p=period.value;
  document.querySelectorAll('[data-plan-i18n]').forEach(el=>{const k=el.dataset.planI18n;if(t[k])el.textContent=t[k]});
  $('trialPrice').textContent=fmt(0,c,lang?.value||'ar');
  $('studentPrice').textContent=fmt(price.student[c][p],c,lang?.value||'ar');
  $('professionalPrice').textContent=fmt(price.professional[c][p],c,lang?.value||'ar');
  $('studentPeriod').textContent=t[p];
  $('professionalPeriod').textContent=t[p];
  const root=$('plans');if(root)root.dir=lang?.value==='en'||lang?.value==='fr'?'ltr':'rtl';
 }
 currency.addEventListener('change',render);period.addEventListener('change',render);
 lang?.addEventListener('change',render);render();
})();
:'€')+n.toFixed(2);
 function render(){
  const t=copy[lang?.value||'ar']||copy.ar, c=currency.value, p=period.value;
  document.querySelectorAll('[data-plan-i18n]').forEach(el=>{const k=el.dataset.planI18n;if(t[k])el.textContent=t[k]});
  $('trialPrice').textContent=fmt(0,c);
  $('studentPrice').textContent=fmt(price.student[c][p],c);
  $('professionalPrice').textContent=fmt(price.professional[c][p],c);
  $('studentPeriod').textContent=t[p];
  $('professionalPeriod').textContent=t[p];
  const root=$('plans');if(root)root.dir=lang?.value==='en'||lang?.value==='fr'?'ltr':'rtl';
 }
 currency.addEventListener('change',render);period.addEventListener('change',render);
 lang?.addEventListener('change',render);render();
})();

/* Neutral relative comparison — descriptive only, never a ranking. */
Object.assign(T.en,{
 relativeCompareTitle:'Relative musical comparison',
 relativeCompareSubtitle:'Compare measured differences without ranking works or judging artistic value.',
 relativeCompareButton:'Show descriptive comparison',
 relativeCompareWorking:'Building descriptive comparison…',
 relativeCompareDone:'Descriptive comparison complete.',
 relativeCompareFailed:'Could not build comparison: ',
 relativeCompareSelect:'Select at least one analyzed work.',
 relativeCompareNotice:'EBU is a technical reference, not an aesthetic standard. The selected reference is a calculation anchor only.',
 relativeCompareValue:'Measured value',
 relativeCompareDelta:'Difference from reference',
 relativeCompareMissing:'Not measured',
 relativeCompareNoReference:'No reference selected',
 relativeCompareReferencePrefix:"Reference work: ",
 relativeCompareTrackLabel:"Musical work",
 relativeCompareDisclaimer:"Differences are not a ranking or artistic quality score. Displaying an EBU value does not mean TNMAA is certified as compliant.",
 relativeCompareMustIncludeReference:"The reference work must be included in the selected works.",
 relativeCompareTracksLabel:"Works to compare (up to 28)",
 relativeCompareTracksHint:"Select one or more works. Selection order does not indicate quality ranking.",
 relativeCompareReferenceLabel:"Reference work (optional)",
 relativeCompareReferenceHint:"Selecting a reference calculates numerical differences only; it does not identify a best work."
});
Object.assign(T.fr,{
 relativeCompareTitle:'Comparaison musicale relative',
 relativeCompareSubtitle:'Comparez les différences mesurées sans classer les œuvres ni juger leur valeur artistique.',
 relativeCompareButton:'Afficher la comparaison descriptive',
 relativeCompareWorking:'Construction de la comparaison descriptive…',
 relativeCompareDone:'Comparaison descriptive terminée.',
 relativeCompareFailed:'Comparaison impossible : ',
 relativeCompareSelect:'Sélectionnez au moins une œuvre analysée.',
 relativeCompareNotice:'EBU est une référence technique, pas une norme esthétique. Le morceau de référence sert uniquement d’ancrage de calcul.',
 relativeCompareValue:'Valeur mesurée',
 relativeCompareDelta:'Écart par rapport à la référence',
 relativeCompareMissing:'Non mesuré',
 relativeCompareNoReference:'Aucune référence sélectionnée',
 relativeCompareReferencePrefix:"Œuvre de référence : ",
 relativeCompareTrackLabel:"Œuvre musicale",
 relativeCompareDisclaimer:"Les écarts ne constituent ni un classement ni une note de qualité artistique. L’affichage d’une valeur EBU ne signifie pas que TNMAA est certifié conforme.",
 relativeCompareMustIncludeReference:"L’œuvre de référence doit faire partie des œuvres sélectionnées.",
 relativeCompareTracksLabel:"Œuvres à comparer (jusqu’à 28)",
 relativeCompareTracksHint:"Sélectionnez une ou plusieurs œuvres. L’ordre de sélection ne représente pas un classement qualitatif.",
 relativeCompareReferenceLabel:"Œuvre de référence (facultatif)",
 relativeCompareReferenceHint:"Le choix d’une référence calcule uniquement des écarts numériques ; il ne désigne pas la meilleure œuvre."
});
Object.assign(T.ar,{
 relativeCompareTitle:'المقارنة الموسيقية النسبية',
 relativeCompareSubtitle:'قارن الفروق المقاسة دون ترتيب الأعمال أو الحكم على قيمتها الفنية.',
 relativeCompareButton:'عرض المقارنة الوصفية',
 relativeCompareWorking:'جارٍ إعداد المقارنة الوصفية…',
 relativeCompareDone:'اكتملت المقارنة الوصفية.',
 relativeCompareFailed:'تعذّر إعداد المقارنة: ',
 relativeCompareSelect:'اختر عملاً واحداً على الأقل من الأعمال المحللة.',
 relativeCompareNotice:'EBU مرجع تقني وليس معياراً جمالياً. العمل المرجعي نقطة حسابية فقط.',
 relativeCompareValue:'القيمة المقاسة',
 relativeCompareDelta:'الفرق عن العمل المرجعي',
 relativeCompareMissing:'لم يُقَس',
 relativeCompareNoReference:'دون عمل مرجعي',
 relativeCompareReferencePrefix:"العمل المرجعي: ",
 relativeCompareTrackLabel:"العمل الموسيقي",
 relativeCompareDisclaimer:"لا تمثل الفروق ترتيباً أو تقييماً للجودة الفنية. كما أن عرض قيمة EBU لا يعني أن TNMAA حصل على شهادة مطابقة.",
 relativeCompareMustIncludeReference:"يجب أن يكون العمل المرجعي ضمن الأعمال المختارة.",
 relativeCompareTracksLabel:"الأعمال المراد مقارنتها (حتى 28 عملاً)",
 relativeCompareTracksHint:"يمكنك اختيار عمل واحد أو عدة أعمال. ترتيب الاختيار في القائمة لا يعني ترتيباً في الجودة.",
 relativeCompareReferenceLabel:"العمل المرجعي (اختياري)",
 relativeCompareReferenceHint:"اختيار مرجع يحسب الفروق الرقمية فقط، ولا يحدد العمل الأفضل."
});
setLang(lang.value);

const relativeMetricLabels={
 integrated_lufs_ebu_r128:'Integrated Loudness (LUFS)',
 lra_ebu_tech3342_lu:'Loudness Range · EBU Tech 3342 (LU)',
 lra_approx_lu:'Loudness Range · approximation (LU)',
 sample_peak_dbfs:'Sample Peak (dBFS)',
 true_peak_dbtp_16x:'True Peak · 16× estimate (dBTP)',
 true_peak_dbfs_4x:'Historical True Peak · 4× estimate (dBFS)',
 rms_dbfs:'RMS (dBFS)',
 crest_factor_db:'Crest Factor (dB)',
 spectral_centroid_hz_mean:'Spectral Centroid (Hz)',
 spectral_bandwidth_hz_mean:'Spectral Bandwidth (Hz)',
 spectral_rolloff_85_hz_mean:'Spectral Rolloff 85% (Hz)',
 spectral_flatness_mean:'Spectral Flatness (ratio)',
 estimated_tempo_bpm:'Estimated Tempo (BPM)',
 stereo_correlation:'Stereo Correlation',
 side_to_mid_db:'Side / Mid (dB)'
};
function relativeText(tag,text,className){
 const el=document.createElement(tag);el.textContent=text;if(className)el.className=className;return el;
}
async function loadRelativeComparisonOptions(){
 const tracks=$('relativeTrackSelect'),reference=$('relativeReferenceSelect'),button=$('relativeCompareBtn');
 if(!tracks||!reference||!button)return;
 try{
  const response=await fetch('/api/analyses');const items=await readApiJson(response);
  tracks.innerHTML='';reference.innerHTML='';
  reference.append(new Option(msg('relativeCompareNoReference'),''));
  items.forEach(item=>{
   const label='#'+item.id+' · '+item.file_name;
   tracks.append(new Option(label,String(item.id)));
   reference.append(new Option(label,String(item.id)));
  });
  button.disabled=true;
  tracks.onchange=()=>{button.disabled=tracks.selectedOptions.length===0||tracks.selectedOptions.length>28;};
  reference.onchange=()=>{};
 }catch(error){
  $('relativeCompareStatus').textContent=msg('relativeCompareFailed')+error.message;
 }
}
function renderRelativeComparison(data){
 const host=$('relativeComparisonResult');host.innerHTML='';
 const note=relativeText('p',msg('relativeCompareNotice'),'dashboard-note');host.append(note);
 const selectedReference=data.reference_track_id;
 const heading=selectedReference===null?msg('relativeCompareNoReference'):msg('relativeCompareReferencePrefix')+(data.tracks.find(t=>t.id===selectedReference)?.title||'#'+selectedReference);
 host.append(relativeText('p',heading,'field-hint'));
 (data.metrics||[]).forEach(metric=>{
  const section=document.createElement('section');section.className='relative-metric';
  section.append(relativeText('h3',(relativeMetricLabels[metric.metric]||metric.metric)+' · '+metric.unit));
  const table=document.createElement('table');table.className='relative-comparison-table';
  const thead=document.createElement('thead'),headRow=document.createElement('tr');
  [msg('relativeCompareTrackLabel'),msg('relativeCompareValue'),msg('relativeCompareDelta')].forEach(label=>headRow.append(relativeText('th',label)));
  thead.append(headRow);table.append(thead);
  const tbody=document.createElement('tbody');
  (metric.values||[]).forEach(value=>{
   const row=document.createElement('tr');
   row.append(relativeText('td',value.title));
   row.append(relativeText('td',value.value===null?msg('relativeCompareMissing'):Number(value.value).toFixed(3)));
   row.append(relativeText('td',value.delta_from_reference===null?'—':(value.delta_from_reference>0?'+':'')+Number(value.delta_from_reference).toFixed(3)));
   tbody.append(row);
  });
  table.append(tbody);section.append(table);host.append(section);
 });
 host.append(relativeText('p',msg('relativeCompareDisclaimer'),'note'));
}
$('relativeCompareBtn')?.addEventListener('click',async()=>{
 const ids=[...$('relativeTrackSelect').selectedOptions].map(option=>Number(option.value));
 const referenceValue=$('relativeReferenceSelect').value;
 const referenceId=referenceValue?Number(referenceValue):null;
 const button=$('relativeCompareBtn'),status=$('relativeCompareStatus');
 if(!ids.length){status.textContent=msg('relativeCompareSelect');return;}
 if(referenceId!==null&&!ids.includes(referenceId)){status.textContent=msg('relativeCompareMustIncludeReference');return;}
 button.disabled=true;status.textContent=msg('relativeCompareWorking');
 try{
  const data=await apiJson('/api/compare/relative',{method:'POST',body:JSON.stringify({analysis_ids:ids,reference_id:referenceId})});
  renderRelativeComparison(data);status.textContent=msg('relativeCompareDone');
 }catch(error){$('relativeComparisonResult').textContent=error.message;status.textContent=msg('relativeCompareFailed')+error.message;}
 finally{button.disabled=$('relativeTrackSelect').selectedOptions.length===0||$('relativeTrackSelect').selectedOptions.length>28;}
});
loadRelativeComparisonOptions();


// Google account controls. Authentication enforcement is controlled server-side.
const authButton=$('authButton');
const authStatus=$('authStatus');
function authText(key){
 const current=lang?.value||'ar';
 const labels={
  ar:{login:'تسجيل الدخول عبر Google',logout:'تسجيل الخروج',checking:'التحقق من الحساب…',unavailable:'الدخول غير مهيّأ بعد',signed:'تم تسجيل الدخول'},
  fr:{login:'Connexion avec Google',logout:'Déconnexion',checking:'Vérification du compte…',unavailable:'Connexion non configurée',signed:'Connecté'},
  en:{login:'Sign in with Google',logout:'Sign out',checking:'Checking account…',unavailable:'Sign-in is not configured',signed:'Signed in'}
 };
 return (labels[current]||labels.ar)[key];
}
async function refreshAuthState(){
 if(!authButton)return;
 authButton.disabled=true;
 authStatus.textContent=authText('checking');
 try{
  const response=await fetch('/api/auth/me',{credentials:'same-origin'});
  if(response.ok){
   authButton.textContent=authText('logout');
   authButton.dataset.authenticated='true';
   const payload=await response.json();
   authStatus.textContent=payload.user?.display_name||payload.user?.email||authText('signed');
  }else if(response.status===401){
   authButton.textContent=authText('login');
   authButton.dataset.authenticated='false';
   authStatus.textContent='';
  }else{
   authButton.textContent=authText('login');
   authButton.dataset.authenticated='false';
   authStatus.textContent=authText('unavailable');
  }
 }catch(_error){
  authButton.textContent=authText('login');
  authButton.dataset.authenticated='false';
  authStatus.textContent=authText('unavailable');
 }
 authButton.disabled=false;
}
authButton?.addEventListener('click',async()=>{
 if(authButton.dataset.authenticated!=='true'){
  window.location.assign('/api/auth/google/start');
  return;
 }
 authButton.disabled=true;
 const csrf=document.cookie.split('; ').find(item=>item.startsWith('tnmaa_csrf='))?.split('=').slice(1).join('=')||'';
 try{
  const response=await fetch('/api/auth/logout',{
   method:'POST',
   credentials:'same-origin',
   headers:{'X-CSRF-Token':csrf}
  });
  if(!response.ok)throw new Error('logout failed');
  window.location.reload();
 }catch(_error){
  authStatus.textContent='تعذّر تسجيل الخروج؛ أعد المحاولة.';
  authButton.disabled=false;
 }
});
lang?.addEventListener('change',()=>{
 if(authButton)refreshAuthState();
});
refreshAuthState();
