'use strict';

const API_BASE_URL = 'https://inventario-de-esika.onrender.com/api';

const grid = document.getElementById('productosGrid');
const statusBox = document.getElementById('apiStatus');
const productDialog = document.getElementById('productDialog');
const categoryDialog = document.getElementById('categoryDialog');
const productForm = document.getElementById('productForm');
const categoryForm = document.getElementById('categoryForm');
const searchInput = document.getElementById('searchInput');
const categoryFilter = document.getElementById('categoryFilter');
const stockFilter = document.getElementById('stockFilter');
const productImageInput = document.getElementById('productImage');
const imagePreview = document.getElementById('imagePreview');
const authScreen = document.getElementById('authScreen');
const appShell = document.getElementById('appShell');
const authMessage = document.getElementById('authMessage');
const loginForm = document.getElementById('loginForm');
const registerForm = document.getElementById('registerForm');

let products = [];
let categories = [];
let noticeTimer;
let previewObjectUrl = null;

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, (character) => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;'
  })[character]);
}

function formatNumber(value) {
  return new Intl.NumberFormat('es-CO').format(Number(value) || 0);
}

function formatMoney(value) {
  const amount = new Intl.NumberFormat('es-CO', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(Number(value) || 0);
  return `$ ${amount}`;
}

function getApiError(data, status) {
  if (data && typeof data.detail === 'string') return data.detail;
  if (data && typeof data === 'object') {
    const messages = Object.entries(data).flatMap(([field, errors]) => {
      const errorList = Array.isArray(errors) ? errors : [errors];
      return errorList.map((error) => field === 'non_field_errors'
        ? String(error)
        : `${field}: ${String(error)}`);
    });
    if (messages.length) return messages.join(' ');
  }
  return `La solicitud falló (HTTP ${status}).`;
}

async function apiRequest(path, options = {}) {
  const headers = { Accept: 'application/json', ...options.headers };
  const token = sessionStorage.getItem('inventoryToken');
  if (token) headers.Authorization = `Token ${token}`;
  if (options.body && !(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });
  } catch (error) {
    throw new Error(`No se pudo conectar con el servidor de inventario. ${error.message}`);
  }

  if (response.status === 401 && token) {
    sessionStorage.removeItem('inventoryToken');
    showAuthScreen('Tu sesión terminó. Inicia sesión nuevamente para entrar.');
  }

  const responseText = await response.text();
  let data = null;
  if (responseText) {
    try {
      data = JSON.parse(responseText);
    } catch (error) {
      if (response.ok) throw new Error('El servidor devolvió una respuesta no válida.');
      data = { detail: responseText };
    }
  }
  if (!response.ok) throw new Error(getApiError(data, response.status));
  return data;
}

function showNotice(message, type = 'success', timeout = 4500) {
  window.clearTimeout(noticeTimer);
  statusBox.textContent = message;
  statusBox.className = `notice notice-${type}`;
  statusBox.hidden = false;
  if (timeout) {
    noticeTimer = window.setTimeout(() => {
      statusBox.hidden = true;
    }, timeout);
  }
}

function showTableMessage(message, isError = false) {
  const row = document.createElement('tr');
  const cell = document.createElement('td');
  cell.colSpan = 7;
  cell.className = `table-message${isError ? ' error' : ''}`;
  cell.textContent = message;
  row.appendChild(cell);
  grid.replaceChildren(row);
}

function getProductStatus(product) {
  if (!product.activo) return { label: 'Inactivo', className: 'status-inactive' };
  if (Number(product.stock) === 0) return { label: 'Agotado', className: 'status-empty' };
  if (Number(product.stock) <= 5) return { label: 'Stock bajo', className: 'status-low' };
  return { label: 'Disponible', className: 'status-available' };
}

function renderProduct(product) {
  const name = product.nombre || 'Producto sin nombre';
  const status = getProductStatus(product);
  const initials = name.trim().slice(0, 1).toLocaleUpperCase('es');
  const category = product.categoria_nombre || 'Sin categoría';
  const description = product.descripcion || 'Sin descripción';
  const imageUrl = getProductImageUrl(product.imagen);
  const row = document.createElement('tr');

  row.innerHTML = `
    <td>
      <div class="product-cell">
        ${imageUrl
          ? `<img class="product-avatar product-photo" src="${escapeHtml(imageUrl)}" alt="${escapeHtml(initials)}" loading="lazy">`
          : `<span class="product-avatar" aria-hidden="true">${escapeHtml(initials)}</span>`}
        <span>
          <strong class="product-name">${escapeHtml(name)}</strong>
          <span class="product-description">${escapeHtml(description)}</span>
        </span>
      </div>
    </td>
    <td>${escapeHtml(category)}</td>
    <td class="price-cell">${formatMoney(product.precio)}</td>
    <td class="stock-cell">${formatNumber(product.stock)}<span class="stock-unit">uds.</span></td>
    <td class="total-cell">${formatMoney(product.total)}</td>
    <td><span class="status-badge ${status.className}">${status.label}</span></td>
    <td>
      ${product.editable
        ? `<span class="row-actions">
            <button class="row-action" type="button" data-action="edit" data-id="${Number(product.id)}" aria-label="Editar ${escapeHtml(name)}" title="Editar">✎</button>
            <button class="row-action delete" type="button" data-action="delete" data-id="${Number(product.id)}" aria-label="Eliminar ${escapeHtml(name)}" title="Eliminar">×</button>
          </span>`
        : '<span class="shared-product-badge">Catálogo ESIKA</span>'}
    </td>
  `;
  return row;
}

function getProductImageUrl(value) {
  if (typeof value !== 'string' || !value.trim()) return '';
  try {
    const apiOrigin = new URL(API_BASE_URL).origin;
    const imageUrl = new URL(value, `${apiOrigin}/`);
    if (imageUrl.protocol !== 'http:' && imageUrl.protocol !== 'https:') return '';
    return imageUrl.href;
  } catch (error) {
    return '';
  }
}

function getFilteredProducts() {
  const query = searchInput.value.trim().toLocaleLowerCase('es');
  const selectedCategory = categoryFilter.value;
  const selectedStock = stockFilter.value;

  return products.filter((product) => {
    const searchText = `${product.nombre || ''} ${product.descripcion || ''} ${product.categoria_nombre || ''}`
      .toLocaleLowerCase('es');
    const matchesSearch = !query || searchText.includes(query);
    const matchesCategory = !selectedCategory || String(product.categoria || '') === selectedCategory;
    const stock = Number(product.stock) || 0;
    const matchesStock = !selectedStock
      || (selectedStock === 'available' && product.activo && stock > 5)
      || (selectedStock === 'low' && product.activo && stock > 0 && stock <= 5)
      || (selectedStock === 'empty' && product.activo && stock === 0)
      || (selectedStock === 'inactive' && !product.activo);
    return matchesSearch && matchesCategory && matchesStock;
  });
}

function renderProducts() {
  const visibleProducts = getFilteredProducts();
  grid.replaceChildren(...visibleProducts.map(renderProduct));

  if (!visibleProducts.length) {
    showTableMessage(products.length
      ? 'No hay productos que coincidan con estos filtros.'
      : 'Aún no hay productos. Agrega el primero para comenzar.');
  }

  const count = visibleProducts.length;
  const countLabel = `${formatNumber(count)} ${count === 1 ? 'producto' : 'productos'}`;
  document.getElementById('visibleCount').textContent = countLabel;
  document.getElementById('tableSummary').textContent = `Mostrando ${countLabel}`;
}

function renderSummary() {
  const totalUnits = products.reduce((sum, product) => sum + (Number(product.stock) || 0), 0);
  const lowStock = products.filter((product) => product.activo && Number(product.stock) <= 5).length;
  const value = products.reduce((sum, product) => {
    return sum + (Number(product.precio) || 0) * (Number(product.stock) || 0);
  }, 0);

  document.getElementById('totalProducts').textContent = formatNumber(products.length);
  document.getElementById('totalUnits').textContent = formatNumber(totalUnits);
  document.getElementById('lowStockProducts').textContent = formatNumber(lowStock);
  document.getElementById('inventoryValue').textContent = formatMoney(value);
}

function renderCategories() {
  const currentFilter = categoryFilter.value;
  const currentProductCategory = document.getElementById('productCategory').value;
  categoryFilter.replaceChildren(new Option('Todas las categorías', ''));
  document.getElementById('productCategory').replaceChildren(new Option('Sin categoría', ''));

  categories.forEach((category) => {
    categoryFilter.add(new Option(category.nombre, category.id));
    document.getElementById('productCategory').add(new Option(category.nombre, category.id));
  });

  if (categories.some((category) => String(category.id) === currentFilter)) {
    categoryFilter.value = currentFilter;
  }
  if (categories.some((category) => String(category.id) === currentProductCategory)) {
    document.getElementById('productCategory').value = currentProductCategory;
  }
}

function getCollection(data, label) {
  const collection = Array.isArray(data) ? data : data && data.results;
  if (!Array.isArray(collection)) throw new Error(`La respuesta de ${label} no tiene el formato esperado.`);
  return collection;
}

async function loadInventory() {
  showTableMessage('Cargando inventario...');
  try {
    const [productData, categoryData] = await Promise.all([
      apiRequest('/productos/'),
      apiRequest('/categorias/')
    ]);
    products = getCollection(productData, 'productos');
    categories = getCollection(categoryData, 'categorías');
    renderCategories();
    renderSummary();
    renderProducts();
    statusBox.hidden = true;
    return true;
  } catch (error) {
    showTableMessage(error.message, true);
    showNotice(`${error.message} Comprueba que Django esté ejecutándose y vuelve a intentarlo.`, 'error', 0);
    return false;
  }
}

function openProductDialog(product = null) {
  productForm.reset();
  clearImagePreview();
  document.getElementById('productFormError').hidden = true;
  document.getElementById('productId').value = product ? product.id : '';
  document.getElementById('productDialogTitle').textContent = product ? 'Editar producto' : 'Agregar producto';
  document.getElementById('saveProductButton').textContent = product ? 'Guardar cambios' : 'Guardar producto';
  document.getElementById('productName').value = product ? product.nombre : '';
  document.getElementById('productDescription').value = product ? product.descripcion || '' : '';
  document.getElementById('productPrice').value = product ? product.precio : '';
  document.getElementById('productStock').value = product ? product.stock : '';
  document.getElementById('productActive').checked = product ? Boolean(product.activo) : true;
  productImageInput.value = '';
  if (product && product.imagen) {
    showImagePreview(getProductImageUrl(product.imagen), 'Imagen actual');
  }
  renderCategories();
  document.getElementById('productCategory').value = product && product.categoria ? product.categoria : '';
  productDialog.showModal();
  document.getElementById('productName').focus();
}

function setFormError(elementId, message) {
  const errorBox = document.getElementById(elementId);
  errorBox.textContent = message;
  errorBox.hidden = false;
}

async function saveProduct(event) {
  event.preventDefault();
  if (!productForm.reportValidity()) return;

  const saveButton = document.getElementById('saveProductButton');
  const productId = document.getElementById('productId').value;
  const categoryId = document.getElementById('productCategory').value;
  const image = productImageInput.files[0];
  if (image && !isValidProductImage(image)) {
    setFormError('productFormError', 'El archivo debe ser una imagen JPG, PNG, GIF o WEBP de máximo 5 MB.');
    return;
  }
  const payload = new FormData();
  payload.append('nombre', document.getElementById('productName').value.trim());
  payload.append('descripcion', document.getElementById('productDescription').value.trim());
  payload.append('precio', document.getElementById('productPrice').value);
  payload.append('stock', document.getElementById('productStock').value);
  payload.append('categoria', categoryId);
  payload.append('activo', String(document.getElementById('productActive').checked));
  if (image) payload.append('imagen', image);

  saveButton.disabled = true;
  document.getElementById('productFormError').hidden = true;
  try {
    await apiRequest(productId ? `/productos/${productId}/` : '/productos/', {
      method: productId ? 'PATCH' : 'POST',
      body: payload
    });
    productDialog.close();
    const loaded = await loadInventory();
    if (loaded) showNotice(productId ? 'Producto actualizado correctamente.' : 'Producto agregado correctamente.');
  } catch (error) {
    setFormError('productFormError', error.message);
  } finally {
    saveButton.disabled = false;
  }
}

function isValidProductImage(file) {
  const allowedTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp'];
  return allowedTypes.includes(file.type) && file.size <= 5 * 1024 * 1024;
}

function showImagePreview(source, label) {
  if (!source) return;
  document.getElementById('imagePreviewPhoto').src = source;
  document.getElementById('imagePreviewLabel').textContent = label;
  imagePreview.hidden = false;
}

function showAuthScreen(message = '') {
  authScreen.hidden = false;
  appShell.hidden = true;
  switchAuthForm('login');
  authMessage.textContent = message;
  authMessage.hidden = !message;
  document.getElementById('loginUsername').focus();
}

function showInventory(user) {
  const username = user.username || 'Mi cuenta';
  const displayName = user.first_name && user.first_name.trim()
    ? user.first_name.trim()
    : username;
  const initial = displayName.slice(0, 1).toLocaleUpperCase('es');
  authScreen.hidden = true;
  appShell.hidden = false;
  document.getElementById('welcomeTitle').textContent = `¡Bienvenido, ${displayName}!`;
  document.getElementById('accountName').textContent = displayName;
  document.getElementById('accountInitial').textContent = initial;
  document.getElementById('topbarInitial').textContent = initial;
  document.getElementById('adminLink').hidden = !user.is_superuser;
}

function switchAuthForm(mode) {
  const showRegister = mode === 'register';
  loginForm.hidden = showRegister;
  registerForm.hidden = !showRegister;
  document.getElementById('loginTab').classList.toggle('active', !showRegister);
  document.getElementById('registerTab').classList.toggle('active', showRegister);
  document.getElementById('loginTab').setAttribute('aria-selected', String(!showRegister));
  document.getElementById('registerTab').setAttribute('aria-selected', String(showRegister));
  document.getElementById('authTitle').textContent = showRegister
    ? 'Crea tu cuenta'
    : 'Bienvenido a tu inventario';
  authMessage.hidden = true;
  authMessage.textContent = '';
}

function showAuthError(error) {
  authMessage.textContent = error.message;
  authMessage.hidden = false;
}

async function enterInventory(token, user = null) {
  sessionStorage.setItem('inventoryToken', token);
  try {
    const currentUser = user || await apiRequest('/auth/me/');
    showInventory(currentUser);
    await loadInventory();
  } catch (error) {
    sessionStorage.removeItem('inventoryToken');
    showAuthScreen(error.message);
  }
}

async function submitLogin(event) {
  event.preventDefault();
  if (!loginForm.reportValidity()) return;
  const button = document.getElementById('loginButton');
  button.disabled = true;
  authMessage.hidden = true;
  try {
    const result = await apiRequest('/auth/login/', {
      method: 'POST',
      body: JSON.stringify({
        username: document.getElementById('loginUsername').value.trim(),
        password: document.getElementById('loginPassword').value
      })
    });
    if (!result || !result.token) throw new Error('El servidor no devolvió un token de acceso.');
    await enterInventory(result.token);
  } catch (error) {
    showAuthError(error);
  } finally {
    button.disabled = false;
  }
}

async function submitRegistration(event) {
  event.preventDefault();
  if (!registerForm.reportValidity()) return;
  const button = document.getElementById('registerButton');
  button.disabled = true;
  authMessage.hidden = true;
  try {
    const result = await apiRequest('/auth/register/', {
      method: 'POST',
      body: JSON.stringify({
        first_name: document.getElementById('registerFirstName').value.trim(),
        username: document.getElementById('registerUsername').value.trim(),
        email: document.getElementById('registerEmail').value.trim(),
        password: document.getElementById('registerPassword').value,
        password_confirm: document.getElementById('registerPasswordConfirm').value
      })
    });
    if (!result || !result.token || !result.user) {
      throw new Error('El servidor no devolvió los datos de acceso esperados.');
    }
    await enterInventory(result.token, result.user);
  } catch (error) {
    showAuthError(error);
  } finally {
    button.disabled = false;
  }
}

async function logout() {
  try {
    await apiRequest('/auth/logout/', { method: 'POST' });
    sessionStorage.removeItem('inventoryToken');
    showAuthScreen('Sesión cerrada correctamente.');
  } catch (error) {
    sessionStorage.removeItem('inventoryToken');
    showAuthScreen(`Se cerró la sesión en este navegador, pero no se pudo confirmar con el servidor: ${error.message}`);
  }
}

function clearImagePreview() {
  if (previewObjectUrl) {
    URL.revokeObjectURL(previewObjectUrl);
    previewObjectUrl = null;
  }
  document.getElementById('imagePreviewPhoto').removeAttribute('src');
  imagePreview.hidden = true;
}

productImageInput.addEventListener('change', () => {
  const image = productImageInput.files[0];
  document.getElementById('productFormError').hidden = true;
  if (!image) {
    clearImagePreview();
    return;
  }
  if (!isValidProductImage(image)) {
    productImageInput.value = '';
    clearImagePreview();
    setFormError('productFormError', 'El archivo debe ser una imagen JPG, PNG, GIF o WEBP de máximo 5 MB.');
    return;
  }
  clearImagePreview();
  previewObjectUrl = URL.createObjectURL(image);
  showImagePreview(previewObjectUrl, image.name);
});

async function saveCategory(event) {
  event.preventDefault();
  if (!categoryForm.reportValidity()) return;

  const saveButton = document.getElementById('saveCategoryButton');
  saveButton.disabled = true;
  document.getElementById('categoryFormError').hidden = true;
  try {
    const category = await apiRequest('/categorias/', {
      method: 'POST',
      body: JSON.stringify({ nombre: document.getElementById('categoryName').value.trim() })
    });
    categoryDialog.close();
    categoryForm.reset();
    const loaded = await loadInventory();
    if (loaded && category && category.id) {
      document.getElementById('productCategory').value = String(category.id);
      showNotice('Categoría creada correctamente. Ya puedes asignarla a un producto.');
    }
  } catch (error) {
    setFormError('categoryFormError', error.message);
  } finally {
    saveButton.disabled = false;
  }
}

async function handleProductAction(event) {
  const button = event.target.closest('button[data-action]');
  if (!button) return;

  const product = products.find((item) => Number(item.id) === Number(button.dataset.id));
  if (!product) {
    showNotice('No se encontró el producto seleccionado. Actualiza la lista.', 'error');
    return;
  }

  if (button.dataset.action === 'edit') {
    openProductDialog(product);
    return;
  }

  if (button.dataset.action === 'delete'
    && window.confirm(`¿Eliminar "${product.nombre}" del inventario? Esta acción no se puede deshacer.`)) {
    button.disabled = true;
    try {
      await apiRequest(`/productos/${product.id}/`, { method: 'DELETE' });
      const loaded = await loadInventory();
      if (loaded) showNotice('Producto eliminado correctamente.');
    } catch (error) {
      showNotice(error.message, 'error');
      button.disabled = false;
    }
  }
}

document.getElementById('addProductButton').addEventListener('click', () => openProductDialog());
document.getElementById('addCategoryButton').addEventListener('click', () => {
  categoryForm.reset();
  document.getElementById('categoryFormError').hidden = true;
  categoryDialog.showModal();
  document.getElementById('categoryName').focus();
});
document.getElementById('refreshButton').addEventListener('click', loadInventory);
document.getElementById('loginTab').addEventListener('click', () => switchAuthForm('login'));
document.getElementById('registerTab').addEventListener('click', () => switchAuthForm('register'));
document.getElementById('logoutButton').addEventListener('click', logout);
document.getElementById('searchInput').addEventListener('input', renderProducts);
document.getElementById('categoryFilter').addEventListener('change', renderProducts);
document.getElementById('stockFilter').addEventListener('change', renderProducts);
document.getElementById('productosGrid').addEventListener('click', handleProductAction);
productForm.addEventListener('submit', saveProduct);
categoryForm.addEventListener('submit', saveCategory);
loginForm.addEventListener('submit', submitLogin);
registerForm.addEventListener('submit', submitRegistration);

document.querySelectorAll('[data-close]').forEach((button) => {
  button.addEventListener('click', () => {
    document.getElementById(button.dataset.close).close();
  });
});

document.getElementById('todayDate').textContent = new Intl.DateTimeFormat('es-CO', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  year: 'numeric'
}).format(new Date()).toLocaleUpperCase('es');

const savedToken = sessionStorage.getItem('inventoryToken');
if (savedToken) {
  enterInventory(savedToken);
} else {
  showAuthScreen();
}
